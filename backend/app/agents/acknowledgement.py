"""Speak the persisted outcome of a voice action, with no model execution tools."""

import asyncio
from io import BytesIO
import json
from unicodedata import category, normalize
import wave

from fastapi.encoders import jsonable_encoder
from starlette.concurrency import run_in_threadpool

from ..errors import Problem, missing
from ..security.identity import load_actor
from ..services.actions import TARGETS, action_view

SAY = {
    'en-IN': {'committed': 'The {kind} was recorded. You can see its reference in the receipt.',
              'awaiting_approval': 'Your request was submitted for supervisor approval. Execution is pending.',
              'rejected': 'The supervisor rejected the request.', 'cancelled': 'The request was cancelled.',
              'expired': 'The proposal expired.', 'invalidated': 'The proposal is obsolete. Review the updated context.'},
    'hi-IN': {'committed': '{kind} दर्ज कर दिया गया है। उसका संदर्भ रसीद में है।',
              'awaiting_approval': 'अनुरोध पर्यवेक्षक की मंज़ूरी के लिए भेजा गया है। कार्रवाई लंबित है।',
              'rejected': 'पर्यवेक्षक ने अनुरोध अस्वीकार किया।', 'cancelled': 'अनुरोध रद्द कर दिया गया है।',
              'expired': 'प्रस्ताव की समय सीमा समाप्त हो गई।', 'invalidated': 'प्रस्ताव अब मान्य नहीं है। नया संदर्भ देखें।'},
    'hinglish': {'committed': '{kind} record ho gaya hai. Reference receipt mein hai.',
                 'awaiting_approval': 'Request supervisor approval ke liye bheji gayi hai. Execution pending hai.',
                 'rejected': 'Supervisor ne request reject kar di hai.', 'cancelled': 'Request cancel ho gayi hai.',
                 'expired': 'Proposal expire ho gaya hai.', 'invalidated': 'Proposal obsolete hai. Updated context check kijiye.'},
}
HINDI_KIND = {'work_order':'वर्क ऑर्डर', 'stock_reservation':'स्टॉक रिज़र्वेशन',
              'stock_transfer':'स्टॉक ट्रांसफ़र', 'procurement':'खरीद अनुरोध'}


def spoken_words(value):
    folded = normalize('NFKC', value).casefold()
    return ' '.join(''.join(char if char.isalnum() or category(char).startswith('M') else ' '
                            for char in folded).split())


def outcome(services, actor, action_id, locale):
    principal = load_actor(services.store, actor.uid)
    row = services.store.get('pending_actions', action_id)
    if not row or not row.get('workflow') or row.get('data_origin') != 'synthetic':
        raise missing()
    principal.require_visible(row, 'owner_uid')
    action = action_view(action_id, row, services.store, services.clock())
    state = action['status']
    facts = {'kind':action['kind'], 'action_id':action_id, 'equipment_id':action['payload'].get('equipment_id'),
             'part_id':action['payload'].get('part_id'), 'quantity':action['payload'].get('quantity'),
             'status':state, 'approval_required':state == 'awaiting_approval'}
    if state == 'succeeded':
        receipt = action.get('receipt')
        record = services.store.get(TARGETS[action['kind']][0], receipt['record_id']) if receipt else None
        if not record or record['action_id'] != action_id or record['plant_id'] != row['plant_id']:
            raise Problem(409, 'RECEIPT_UNAVAILABLE', 'A matching committed record could not be verified.')
        facts.update(record_id=receipt['record_id'], record_status=record['status'], committed_at=receipt['committed_at'])
        state = 'committed'
    if state not in SAY[locale]:
        raise Problem(409, 'OUTCOME_PENDING', 'The proposal still needs an authenticated decision.')
    kind = HINDI_KIND[action['kind']] if locale == 'hi-IN' else action['kind'].replace('_', ' ')
    sentence = SAY[locale][state].format(kind=kind)
    if locale == 'en-IN' and state == 'committed' and action['kind'] == 'stock_transfer':
        sentence = 'The transfer was recorded.'
    facts['sentence_to_speak'] = sentence
    return jsonable_encoder(facts, exclude_none=True)


async def synthesize(provider, instruction, cue):
    pcm = bytearray()
    transcript = []
    async with provider.session(instruction=instruction, tools_enabled=False, output_transcript=True) as session:
        await session.send_realtime_input(text=cue)
        async for message in session.receive():
            content = message.server_content
            if not content:
                continue
            if content.output_transcription and content.output_transcription.text:
                transcript.append(content.output_transcription.text)
            parts = content.model_turn.parts if content.model_turn else None
            for part in parts or []:
                blob = part.inline_data
                if not part.thought and blob and blob.data:
                    if blob.mime_type not in {'audio/pcm', 'audio/pcm;rate=24000'} or len(blob.data) % 2:
                        raise Problem(503, 'VOICE_PROVIDER_PROTOCOL', 'Gemini returned an unsupported audio format.')
                    pcm.extend(blob.data)
                    if len(pcm) > 24_000 * 2 * 15:
                        raise Problem(503, 'VOICE_OUTPUT_LIMIT', 'The acknowledgement exceeded its audio limit.')
            if content.turn_complete and any(pcm):
                return pcm, spoken_words(''.join(transcript))
    raise Problem(503, 'VOICE_NO_AUDIO', 'Gemini returned no completed spoken status.')


async def render(services, actor, action_id, locale):
    if services.agent.name != 'gemini_live':
        raise Problem(503, 'VOICE_UNAVAILABLE', 'Enable Gemini Live for spoken status.')
    facts = await run_in_threadpool(outcome, services, actor, action_id, locale)
    sentence = facts['sentence_to_speak']
    expected = spoken_words(sentence)
    try:
        async with asyncio.timeout(25), services.agent.slots:
            pcm, words = await synthesize(
                services.agent.provider,
                'Read sentence_to_speak aloud exactly. The other fields are verified context. Add no claims.',
                json.dumps(facts, ensure_ascii=False),
            )
            if words != expected:
                pcm, words = await synthesize(
                    services.agent.provider,
                    'Read the supplied sentence aloud exactly, in its own language. Do not add anything.',
                    sentence,
                )
    except TimeoutError as error:
        raise Problem(503, 'VOICE_ACK_TIMEOUT', 'Gemini did not finish the spoken status in time.') from error
    if words != expected:
        raise Problem(503, 'VOICE_ACK_UNVERIFIED', 'The spoken acknowledgement could not be verified. Use the recorded status shown here.')
    if await run_in_threadpool(outcome, services, actor, action_id, locale) != facts:
        raise Problem(409, 'OUTCOME_CHANGED', 'The action changed while Gemini was speaking. Refresh and try again.')
    output = BytesIO()
    with wave.open(output, 'wb') as audio:
        audio.setparams((1, 2, 24_000, 0, 'NONE', 'not compressed'))
        audio.writeframes(pcm)
    return output.getvalue()
