"""Observe provider event ordering with synthetic overlap and an optional delayed read-only tool."""

import asyncio
import json
from pathlib import Path
from time import perf_counter
import wave

from google.genai import types

from gemini_probe import ROOT, ProbeFailure, live_config, parser, run


async def probe(client,model,args):
    events = []
    started = perf_counter()
    stamp = lambda: round((perf_counter()-started)*1000,2)
    fixture = ROOT/'.tools/p008-5-correction.wav'
    with wave.open(str(fixture),'rb') as speech:
        pcm = speech.readframes(32000)
    tool = types.FunctionDeclaration(name='lookup_demo_asset',description='Return a synthetic asset code.',
        behavior=types.Behavior.BLOCKING, parameters_json_schema={'type':'object','properties':{}})
    config = live_config(tools=[types.Tool(function_declarations=[tool])] if args.tool else [],
        realtime_input_config=types.RealtimeInputConfig(activity_handling=types.ActivityHandling.START_OF_ACTIVITY_INTERRUPTS),
        system_instruction='Read the requested script slowly. When there is a new request, respond normally.')
    feeder = delayed = None
    cancelled = False
    followup_audio = False
    old_audio_after_interrupt = 0
    interrupted = False
    try:
        async with client.live.connect(model=model,config=config) as session:
            events.append(('connected',stamp()))

            async def overlap():
                events.append(('overlap_started',stamp()))
                for i in range(0,len(pcm),640):
                    await session.send_realtime_input(audio=types.Blob(data=pcm[i:i+640],mime_type='audio/pcm;rate=16000'))
                    await asyncio.sleep(.02)
                await session.send_realtime_input(audio_stream_end=True)

            async def respond(call):
                await asyncio.sleep(4)
                events.append(('delayed_tool_response',stamp()))
                await session.send_tool_response(function_responses=types.FunctionResponse(
                    id=call.id,name=call.name,response={'asset':'C-07','origin':'synthetic'}))

            await session.send_realtime_input(text=('Call lookup_demo_asset now, then read the code aloud.' if args.tool else
                ' '.join(f'Item {i}. This is the scheduled inspection record for a conveyor.' for i in range(1,33))))
            call_ids = set()
            async for message in session.receive():
                if message.tool_call and args.tool and feeder is None:
                    call = message.tool_call.function_calls[0]
                    call_ids.add(call.id)
                    events.append(('tool_call',stamp()))
                    feeder = asyncio.create_task(overlap())
                    delayed = asyncio.create_task(respond(call))
                if message.tool_call_cancellation and call_ids.intersection(message.tool_call_cancellation.ids or []):
                    cancelled = True
                    if delayed:
                        delayed.cancel()
                    events.append(('tool_cancelled',stamp()))
                content = message.server_content
                if not content:
                    continue
                if content.model_turn and any(part.inline_data for part in content.model_turn.parts):
                    if interrupted:
                        old_audio_after_interrupt += 1
                    if not any(kind=='first_audio' for kind,_ in events):
                        events.append(('first_audio',stamp()))
                    if not args.tool and feeder is None:
                        feeder = asyncio.create_task(overlap())
                if content.interrupted:
                    events.append(('interrupted',stamp()))
                    interrupted = True
                if content.turn_complete:
                    events.append(('first_turn_complete',stamp()))
            if feeder:
                await feeder
                await session.send_realtime_input(text='For the next response say, follow up received.')
                async with asyncio.timeout(12):
                    async for message in session.receive():
                        content = message.server_content
                        if content and content.model_turn and any(p.inline_data for p in content.model_turn.parts):
                            events.append(('continued_audio',stamp()))
                            followup_audio = True
                            break
    finally:
        for task in (feeder,delayed):
            if task and not task.done():
                task.cancel()
        await asyncio.gather(*(task for task in (feeder,delayed) if task),return_exceptions=True)
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps({'mode':'delayed_read_only' if args.tool else 'automatic_vad',
            'events_ms':events,'tool_cancelled':cancelled,'continued_audio':followup_audio,
            'old_audio_messages_after_interrupt':old_audio_after_interrupt},indent=2)+'\n',encoding='utf-8')
    if not any(kind in {'interrupted','tool_cancelled'} for kind,_ in events):
        raise ProbeFailure('No provider interruption or tool cancellation signal observed.')
    print('Real provider event observed. Timings recorded without credentials or transcripts.')


if __name__=='__main__':
    options = parser(__doc__)
    options.add_argument('--tool',action='store_true')
    options.add_argument('--output',type=Path,required=True)
    raise SystemExit(run(probe,options.parse_args()))
