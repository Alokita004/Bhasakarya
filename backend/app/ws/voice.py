"""Authenticated push-to-talk bridge between browser PCM and Gemini Live."""

import asyncio
import logging
from base64 import b64decode, b64encode
from binascii import Error as Base64Error
from collections import deque
from contextlib import aclosing
from dataclasses import replace
from datetime import datetime, timezone
from functools import partial
from time import monotonic
from uuid import uuid4

from fastapi import APIRouter, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.encoders import jsonable_encoder
from google.genai import types
import jwt
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from ..agents.providers import SYSTEM
from ..agents.tools import AgentTools, VOICE_CORRECTION
from ..dependencies import ActorDep, ServicesDep
from ..errors import Problem
from ..models.agent import AgentInput
from ..models.voice import AudioFrame, Barge, Frame, InputStart, Start, VoiceTicketInput, VoiceTicketResult
from .probe import CorrectionProbeProvider
from .tickets import now

router = APIRouter()
log = logging.getLogger('uvicorn.error.bhashakarya')
MAX_FRAME = 32 * 1024
RECORD_SECONDS = 60
RESPONSE_SECONDS = 50
PCM_CHUNK = 640
CORRECTION_TRANSCRIPT_SECONDS = 1.25
INSTANCE_MARKER = uuid4().hex[:12]


@router.post('/voice/tickets', status_code=201, response_model=VoiceTicketResult)
async def voice_ticket(command: VoiceTicketInput, request: Request, response: Response, actor: ActorDep, services: ServicesDep):
    if services.agent.name != 'gemini_live' and services.settings.voice_cloud_trial != 'admission':
        raise Problem(503, 'VOICE_UNAVAILABLE', 'Enable the Gemini provider to use native voice.')
    if not services.settings.voice_allowed(actor.uid):
        raise Problem(403, 'FORBIDDEN', 'This employee is outside the approved voice trial.')
    origin = request.headers.get('Origin')
    if origin not in services.settings.origins:
        raise Problem(403, 'VOICE_ORIGIN_DENIED', 'This origin cannot open a voice connection.')
    _, session = await run_in_threadpool(partial(services.contexts.current, actor, command.session_id,
                                                 command.context_version, allow_expired_input=True))
    if session['plant_id'] != command.plant_id:
        raise Problem(404, 'NOT_FOUND', 'The requested resource was not found.')
    # ActorDep verified this exact bearer; read its expiration for the ticket lifetime.
    token = request.headers['authorization'].split(None, 1)[1]
    try:
        verified_expiry = datetime.fromtimestamp(jwt.decode(token, options={'verify_signature': False})['exp'], timezone.utc)
    except (jwt.InvalidTokenError, ValueError, KeyError, TypeError, OverflowError) as error:
        raise Problem(401, 'INVALID_TOKEN', 'The session token is invalid.') from error
    response.headers['Cache-Control'] = 'no-store'
    return await run_in_threadpool(services.voice_tickets.issue, actor, command, origin, verified_expiry)


class ProtocolError(Exception):
    def __init__(self, code, error_code):
        self.code = code
        self.error_code = error_code


class Channel:
    def __init__(self, websocket):
        self.socket = websocket
        self.sequence = 0

    async def read(self):
        message = await self.socket.receive()
        if message['type'] == 'websocket.disconnect':
            raise WebSocketDisconnect(message['code'])
        text = message.get('text')
        if text is None:
            raise ProtocolError(1007, 'VOICE_INVALID_FRAME')
        if len(text.encode()) > MAX_FRAME:
            raise ProtocolError(1009, 'VOICE_FRAME_TOO_LARGE')
        return Frame.model_validate_json(text)

    async def send(self, kind, **payload):
        self.sequence += 1
        async with asyncio.timeout(5):
            await self.socket.send_json({'v': 1, 'type': kind, 'seq': self.sequence, 'payload': jsonable_encoder(payload)})


async def incoming(channel, session, state, generation, barge_enabled, tools, corrected):
    sequence = 0
    total_bytes = 0
    while True:
        frame = await channel.read()
        if barge_enabled and frame.type == 'input.barge' and state.is_set():
            barge = Barge.model_validate(frame.payload)
            if barge.generation != generation:
                raise ProtocolError(1007, 'VOICE_INVALID_STATE')
            if barge.pre_roll_b64:
                try:
                    audio = b64decode(barge.pre_roll_b64, validate=True)
                except Base64Error as error:
                    raise ProtocolError(1007, 'VOICE_INVALID_AUDIO') from error
                if not audio or len(audio) % PCM_CHUNK or len(audio) > PCM_CHUNK * 6:
                    raise ProtocolError(1007, 'VOICE_INVALID_AUDIO')
            log.info('voice_barge_received generation=%d frames=%d', generation, sequence)
            return barge
        if frame.type == 'input.interrupt' and not frame.payload:
            return 'interrupted'
        if frame.type == 'input.end' and not frame.payload and not state.is_set():
            if not total_bytes:
                return 'empty'
            state.set()
            tools.input_finished_at = monotonic()
            if barge_enabled:
                tools.emit('user_request_received')
            if corrected:
                tools.emit('corrected_utterance_received')
                log.info('voice_correction_input_ended generation=%d frames=%d', generation, sequence)
            await session.send_realtime_input(activity_end=types.ActivityEnd())
        elif frame.type == 'audio.in' and not state.is_set():
            chunk = AudioFrame.model_validate(frame.payload)
            try:
                audio = b64decode(chunk.pcm_b64, validate=True)
            except Base64Error as error:
                raise ProtocolError(1007, 'VOICE_INVALID_AUDIO') from error
            if len(audio) != PCM_CHUNK or chunk.chunk_seq != sequence:
                raise ProtocolError(1007, 'VOICE_INVALID_AUDIO')
            sequence += 1
            total_bytes += len(audio)
            if total_bytes > RECORD_SECONDS * 32_000:
                raise ProtocolError(1009, 'VOICE_AUDIO_LIMIT')
            await session.send_realtime_input(audio=types.Blob(data=audio, mime_type='audio/pcm;rate=16000'))
        else:
            raise ProtocolError(1007, 'VOICE_INVALID_STATE')


async def correction_order(session, tools, retiring):
    """Keep correction tool calls behind any independently delivered speech evidence."""
    stream = aiter(session.receive())
    backlog = deque()
    pending = None

    async def receive(timeout=None):
        nonlocal pending
        if pending is None:
            pending = asyncio.ensure_future(anext(stream))
        done, _ = await asyncio.wait({pending}, timeout=timeout)
        if not done:
            return None
        task, pending = pending, None
        try:
            message = task.result()
        except StopAsyncIteration:
            return None
        if message.server_content and not retiring.is_set():
            transcript = message.server_content.input_transcription
            if transcript and transcript.text:
                tools.transcript = (tools.transcript + transcript.text)[-2000:]
        return message

    try:
        while (message := backlog.popleft() if backlog else await receive()) is not None:
            calls = message.tool_call.function_calls if message.tool_call else []
            correction = next((call for call in calls or [] if call.name == VOICE_CORRECTION), None)
            if correction and tools.needs_correction_transcript(correction.args) and not retiring.is_set():
                deadline = monotonic() + CORRECTION_TRANSCRIPT_SECONDS
                cancelled = False
                for _ in range(12):
                    remaining = deadline - monotonic()
                    if remaining <= 0 or retiring.is_set():
                        break
                    later = await receive(remaining)
                    if later is None:
                        break
                    backlog.append(later)
                    content = later.server_content
                    cancellation = getattr(later, 'tool_call_cancellation', None)
                    if (later.go_away or (cancellation and correction.id in (cancellation.ids or []))
                            or (content and content.interrupted)):
                        cancelled = True
                        break
                    if not tools.needs_correction_transcript(correction.args) or (content and content.turn_complete):
                        break
                if cancelled:
                    message = message.model_copy(update={'tool_call': None})
                log.info('voice_correction_evidence observed=%s cancelled=%s',
                         not tools.needs_correction_transcript(correction.args), cancelled)
            yield message
    finally:
        if pending is not None:
            pending.cancel()
            await asyncio.gather(pending, return_exceptions=True)


async def outgoing(channel, session, provider, tools, metadata, input_ended, retiring, barge_enabled, tool_timings):
    async with aclosing(correction_order(session, tools, retiring)) as messages:
        return await send_turn_output(channel, messages, session, provider, tools, metadata, input_ended, retiring,
                                      barge_enabled, tool_timings)


async def send_turn_output(channel, messages, session, provider, tools, metadata, input_ended, retiring,
                           barge_enabled, tool_timings):
    audio_seq = 0
    audio_bytes = 0
    async for message in messages:
        if message.go_away:
            raise Problem(503, 'VOICE_PROVIDER_RECONNECT', 'The voice provider requested a fresh session.')
        if retiring.is_set():
            if message.server_content and message.server_content.interrupted:
                return 'provider_interrupted'
            if message.server_content and message.server_content.turn_complete:
                return 'provider_completed'
            continue
        cancellation = getattr(message, 'tool_call_cancellation', None)
        if cancellation and cancellation.ids:
            tools.emit('stale_tool_result_discarded')
        if message.tool_call:
            if not input_ended.is_set():
                raise Problem(503, 'VOICE_PROVIDER_PROTOCOL', 'The provider requested tools before input ended.')

            async def dispatch(name, args):
                async with asyncio.timeout(12):
                    if retiring.is_set():
                        raise Problem(409, 'STALE_CONTEXT', 'The voice turn was replaced.')
                    began = monotonic()
                    result = await run_in_threadpool(tools.dispatch, name, args)
                    if retiring.is_set():
                        raise Problem(409, 'STALE_CONTEXT', 'The voice turn was replaced.')
                    if len(tool_timings) < 12:
                        tool_timings.append(round((monotonic()-began)*1000, 2))
                    if tools.command.context_version != metadata['context_version']:
                        metadata.update(context_version=tools.command.context_version)
                        await channel.send('context.updated', **metadata, context=tools.context_change)
                    return result

            await provider.send_tools(session, message.tool_call, dispatch)
            if barge_enabled and tools.proposal and not retiring.is_set():
                await channel.send('action.updated', **metadata, action=tools.proposal)
        content = message.server_content
        if content is None:
            continue
        for speaker, transcript in (('user', content.input_transcription), ('agent', content.output_transcription)):
            if transcript and transcript.text and (speaker == 'user' or input_ended.is_set()):
                await channel.send('transcript.final' if transcript.finished else 'transcript.partial',
                                   **metadata, speaker=speaker, text=transcript.text[:1500])
        if content.interrupted:
            await channel.send('playback.stop', **metadata, reason='provider_interrupted')
            return 'provider_interrupted'
        if not input_ended.is_set():
            continue
        parts = content.model_turn.parts if content.model_turn else None
        for part in parts or []:
            blob = part.inline_data
            if part.thought or not blob or not blob.data:
                continue
            if blob.mime_type not in {'audio/pcm', 'audio/pcm;rate=24000'} or len(blob.data) % 2:
                raise Problem(503, 'VOICE_PROVIDER_PROTOCOL', 'The provider returned an unsupported audio format.')
            audio_bytes += len(blob.data)
            if audio_bytes > RESPONSE_SECONDS * 48_000:
                raise Problem(503, 'VOICE_OUTPUT_LIMIT', 'The reply exceeded the audio limit.')
            for offset in range(0, len(blob.data), 12_000):
                pcm = blob.data[offset:offset + 12_000]
                await channel.send('audio.out', **metadata, chunk_seq=audio_seq, pcm_b64=b64encode(pcm).decode('ascii'))
                audio_seq += 1
        if content.turn_complete:
            if not audio_bytes:
                raise Problem(503, 'VOICE_NO_AUDIO', 'The provider completed without a spoken reply.')
            return 'completed'
    raise Problem(503, 'VOICE_NO_AUDIO', 'The voice session ended before a completed reply.')


async def monitor(tools, state):
    deadline = asyncio.get_running_loop().time() + RECORD_SECONDS
    ended = False
    while True:
        await asyncio.sleep(0.7)
        await run_in_threadpool(partial(tools.services.contexts.current, tools.actor, tools.session_id,
                                        None, input_id=tools.input_id))
        current = asyncio.get_running_loop().time()
        if not ended and state.is_set():
            ended = True
            deadline = current + RESPONSE_SECONDS
        if current > deadline:
            raise Problem(503, 'VOICE_TURN_TIMEOUT', 'The voice turn exceeded its deadline.')


async def run_turn(channel, services, grant, start, command, generation, prior=None, *, provider=None):
    turn = uuid4()
    input_id = str(turn)
    context_version = grant.context_version
    metadata = {'turn_id': input_id, 'context_version': context_version, 'generation': generation}
    tools = AgentTools(services, grant.actor, grant.session_id,
        AgentInput(turn_id=turn, text='Spoken input', context_version=context_version,
                   locale=start.locale, allow_proposal=command.allow_proposal),
        uuid4().hex, external=True, input_id=input_id)
    provider = provider or services.agent.provider
    barge_enabled = start.mode == 'barge_in'
    tools.correction_enabled = barge_enabled and generation > 1
    tools.record_voice_evidence = start.correction_probe is None
    result = None
    tool_timings = []
    if prior:
        tools.correction_evidence = prior['evidence']
        tools.emit('interruption_detected')
        tools.emit('playback_cancelled')
    try:
        _, asset_code = await run_in_threadpool(services.contexts.begin_voice, grant.actor, grant.session_id,
                                                     context_version, input_id, prior.get('turn_id') if prior else None)
        instruction = (f'{SYSTEM}\nThe verified current equipment is {asset_code}. Preferred locale: {start.locale}. '
                       'Answer the spoken question aloud. Read-only inspection questions must use the appropriate tool. '
                       'For a work order, retrieve equipment, maintenance history and cited evidence before drafting. '
                       'For material requests, use eligible supplier information where available and summarize any approval requirement. '
                       'When the user explicitly requests a draft and the turn allows it, call the matching preparation tool '
                       'before replying, even if supervisor review will be required. Preparing is not confirming. '
                       'A request about availability or status alone must not draft anything.')
        if tools.correction_enabled:
            instruction += (' An explicit equipment, quantity, or destination correction must call correct_voice_context '
                            'before any enterprise reads or draft. Use the exact spoken asset code with hyphens, such as C-08. '
                            'Do not revise a contextual detail for a question, repeat request, or incidental speech. '
                            'After successful correction retrieve the corrected equipment, cited evidence and inventory before drawing conclusions. '
                            'Restate an existing material request on the corrected asset when a proposal is allowed.')
        drafts = await run_in_threadpool(partial(services.store.query, 'pending_actions', session_id=grant.session_id,
            owner_uid=grant.actor.uid, plant_id=grant.plant_id, status='proposed')) if tools.correction_enabled else []
        latest = next((row for _,row in drafts if row['context_version']==context_version and row['expires_at'] > services.clock()), None)
        if tools.correction_enabled and latest:
            intent = latest.get('intent', {})
            instruction += (f" An active {latest['kind']} draft exists for the previous request. Prior part ID: {intent.get('part_id')}; "
                            f"quantity: {intent.get('quantity')}; destination: {intent.get('destination_warehouse_id') or intent.get('warehouse_id')}. "
                            'Check compatibility on the corrected asset. Ask when the replacement part or quantity is ambiguous.')
        if services.settings.voice_cloud_trial == 'live':
            await run_in_threadpool(services.voice_tickets.reserve_trial_connection, grant)
        connection_started = monotonic()
        async with services.agent.slots, provider.session(allow_proposal=command.allow_proposal,
                                                           instruction=instruction, audio_input=True,
                                                           correction=tools.correction_enabled) as session:
            connection_ms = round((monotonic()-connection_started)*1000, 2)
            await session.send_realtime_input(activity_start=types.ActivityStart())
            await channel.send('input.ready', **metadata, upstream_open_ms=connection_ms)
            if prior:
                log.info('voice_correction_ready generation=%d', generation)
            state = asyncio.Event()
            retiring = asyncio.Event()
            reader = asyncio.create_task(incoming(channel, session, state, generation, barge_enabled, tools, bool(prior)))
            writer = asyncio.create_task(outgoing(channel, session, provider, tools, metadata, state, retiring,
                                                    barge_enabled, tool_timings))
            tasks = [reader, writer, asyncio.create_task(monitor(tools,state))]
            provider_interrupted = False
            try:
                done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                result = next(task for task in tasks if task in done).result()
                if isinstance(result, Barge):
                    retiring.set()
                    await channel.send('playback.stop', **metadata, reason='speech_detected')
                    if not writer.done():
                        began = asyncio.get_running_loop().time()
                        try:
                            async with asyncio.timeout(2.5):
                                await session.send_realtime_input(activity_start=types.ActivityStart())
                                if result.pre_roll_b64:
                                    await session.send_realtime_input(audio=types.Blob(data=b64decode(result.pre_roll_b64),
                                                                            mime_type='audio/pcm;rate=16000'))
                                await session.send_realtime_input(activity_end=types.ActivityEnd())
                                provider_interrupted = await asyncio.shield(writer) == 'provider_interrupted'
                        except (TimeoutError, Problem):
                            pass
                        if provider_interrupted:
                            await channel.send('provider.interrupted', **metadata,
                                               elapsed_ms=round((asyncio.get_running_loop().time()-began)*1000))
                else:
                    for task in done:
                        task.result()
            finally:
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
        if result == 'completed':
            if not barge_enabled:
                tools.emit('user_request_received')
                tools.events.insert(0, tools.events.pop().model_copy(update={'occurred_at':tools.started_at}))
            await run_in_threadpool(partial(services.contexts.remember, grant.actor, grant.session_id,
                                             tools.command.context_version, tools.memory, input_id=input_id))
    finally:
        if not isinstance(result, Barge):
            await run_in_threadpool(services.contexts.end_voice, grant.session_id, input_id)
    if isinstance(result, Barge):
        evidence = {} if start.correction_probe else {
            'playback_stop_ms':result.playback_stop_ms, 'speech_onset_stop_ms':result.speech_onset_stop_ms,
            'provider_interrupted':provider_interrupted}
        return tools.command.context_version, {'turn_id': input_id, 'evidence': evidence}
    if result not in {'completed','provider_interrupted'}:
        await channel.send('playback.stop', **metadata, reason=result)
    if tools.events:
        await channel.send('agent.activity', **metadata, events=tools.events, tool_ms=tool_timings)
    if result != 'completed':
        await channel.send('turn.completed', **metadata, status=result)
        return tools.command.context_version, None
    if tools.citations:
        await channel.send('knowledge.citations', **metadata, citations=list(tools.citations.values()))
    if tools.rows or tools.decision:
        await channel.send('inventory.snapshot', **metadata, rows=tools.rows, decision=tools.decision)
    requests = [item['data'] for item in tools.observations if item['tool'] == 'get_request_status']
    if requests:
        await channel.send('requests.status', **metadata, result=requests[-1])
    if tools.proposal:
        await channel.send('action.updated', **metadata, action=tools.proposal)
    await channel.send('turn.completed', **metadata, status=result)
    return tools.command.context_version, None


@router.websocket('/ws/voice')
async def voice_socket(websocket: WebSocket):
    services = websocket.app.state.services
    origin = websocket.headers.get('origin')
    diagnostic = services.settings.voice_cloud_trial == 'admission'
    if origin not in services.settings.origins or (services.agent.name != 'gemini_live' and not diagnostic) or websocket.url.query:
        await websocket.close(1008)
        return
    await websocket.accept()
    channel = Channel(websocket)
    grant = None
    prior = None
    heartbeat = None
    try:
        async with asyncio.timeout(5):
            frame = await channel.read()
            if frame.type != 'session.start':
                raise ProtocolError(1008, 'VOICE_AUTH_REQUIRED')
            start = Start.model_validate(frame.payload)
            if start.correction_probe and (not diagnostic or start.mode != 'barge_in'):
                raise ProtocolError(1008, 'VOICE_INVALID_STATE')
            uid = None
            if services.settings.mode == 'cloud':
                if not start.id_token:
                    raise ProtocolError(1008, 'VOICE_AUTH_REQUIRED')
                uid = await run_in_threadpool(services.identity.verify, start.id_token)
                if not services.settings.voice_allowed(uid):
                    raise Problem(403, 'FORBIDDEN', 'This employee is outside the approved voice trial.')
            grant = await run_in_threadpool(services.voice_tickets.consume, start.ticket, origin, uid)
        # Limit the socket to the last confirmed lease, including during a Firestore outage.
        remaining = max(0, (grant.renewal_deadline - now()).total_seconds() - 5)
        async with asyncio.timeout(remaining) as lease_timeout:
            async def maintain_lease(active):
                while True:
                    await asyncio.sleep(10)
                    try:
                        expires = await run_in_threadpool(services.voice_tickets.renew, active)
                    except Problem:
                        lease_timeout.reschedule(asyncio.get_running_loop().time())
                        return
                    delay = (expires - now()).total_seconds() - 5
                    lease_timeout.reschedule(asyncio.get_running_loop().time() + max(0, delay))

            heartbeat = asyncio.create_task(maintain_lease(grant))
            _, context = await run_in_threadpool(partial(services.contexts.current, grant.actor, grant.session_id,
                                                        grant.context_version, allow_expired_input=True))
            if diagnostic and not start.correction_probe:
                await channel.send('session.ready', session_id=grant.session_id, context_version=grant.context_version,
                                   ai_provider='mock', instance=INSTANCE_MARKER)
                async with asyncio.timeout(45):
                    await channel.read()
                await websocket.close(1000)
                return
            await channel.send('session.ready', session_id=grant.session_id, plant_id=grant.plant_id,
                               context_version=grant.context_version, equipment_id=context['equipment_id'],
                               mode=start.mode, ai_provider='mock' if diagnostic else 'gemini_live')
            provider = CorrectionProbeProvider(start.correction_probe) if start.correction_probe else None
            for generation in range(1, 9):
                if prior:
                    command = InputStart(allow_proposal=command.allow_proposal)
                else:
                    async with asyncio.timeout(45):
                        frame = await channel.read()
                    if start.mode == 'barge_in' and frame.type == 'input.barge' and generation > 1:
                        barge = Barge.model_validate(frame.payload)
                        if barge.generation != generation-1:
                            raise ProtocolError(1007, 'VOICE_INVALID_STATE')
                        prior = {'evidence': {} if start.correction_probe else {'playback_stop_ms':barge.playback_stop_ms,
                                                 'speech_onset_stop_ms':barge.speech_onset_stop_ms,'provider_interrupted':False}}
                        command = InputStart(allow_proposal=command.allow_proposal)
                    elif frame.type == 'input.start':
                        command = InputStart.model_validate(frame.payload)
                    else:
                        raise ProtocolError(1007, 'VOICE_INVALID_STATE')
                revision, prior = await run_turn(channel, services, grant, start, command, generation, prior,
                                                 provider=provider)
                grant = replace(grant, context_version=revision)
        await websocket.close(1000)
    except WebSocketDisconnect:
        return
    except Exception as error:
        if isinstance(error, Problem):
            close = 1008 if error.status < 500 and error.status != 429 else 1013 if error.status == 429 else 1011
            code, message = error.code, error.message
        elif isinstance(error, ProtocolError):
            close, code, message = error.code, error.error_code, 'The voice connection received an invalid frame.'
        elif isinstance(error, ValidationError):
            close, code, message = 1007, 'VOICE_INVALID_FRAME', 'The voice connection received an invalid frame.'
        elif isinstance(error, TimeoutError):
            close, code, message = 1008 if grant is None else 1011, 'VOICE_TIMEOUT', 'The voice connection timed out. Start a new connection.'
        else:
            log.error('voice_gateway_failure type=%s', type(error).__name__)
            close, code, message = 1011, 'VOICE_UNAVAILABLE', 'The voice connection could not complete.'
        try:
            await channel.send('error', code=code, message=message)
            await websocket.close(close)
        except (WebSocketDisconnect, RuntimeError, TimeoutError, OSError):
            pass
    finally:
        if heartbeat is not None:
            heartbeat.cancel()
            await asyncio.gather(heartbeat, return_exceptions=True)
        if grant:
            try:
                if prior and prior.get('turn_id'):
                    await run_in_threadpool(services.contexts.end_voice, grant.session_id, prior['turn_id'])
            finally:
                try:
                    await run_in_threadpool(services.voice_tickets.release, grant)
                except Problem as error:
                    log.warning('voice_lease_release_failed code=%s', error.code)
