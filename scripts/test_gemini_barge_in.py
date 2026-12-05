"""Observe an automatic VAD interruption on the configured Gemini Live model."""

import asyncio
from pathlib import Path
from time import perf_counter
import wave

from google.genai import types

from gemini_probe import ROOT, ProbeFailure, elapsed, live_config, parser, run


async def probe(client, model, args):
    with wave.open(str(args.wav), 'rb') as recording:
        if (recording.getnchannels(), recording.getsampwidth(), recording.getframerate()) != (1, 2, 16000):
            raise ProbeFailure('Use a mono 16 kHz PCM16 synthetic speech WAV.')
        clip = recording.readframes(32000)
    if not any(clip):
        raise ProbeFailure('Supply a WAV with a spoken opening.')

    async def speak(session):
        for index in range(0, len(clip), 640):
            await session.send_realtime_input(audio=types.Blob(data=clip[index:index+640], mime_type='audio/pcm;rate=16000'))
            await asyncio.sleep(.020)
        await session.send_realtime_input(audio_stream_end=True)

    config = live_config(system_instruction='Recite the supplied items slowly and in full.',
        realtime_input_config=types.RealtimeInputConfig(activity_handling=types.ActivityHandling.START_OF_ACTIVITY_INTERRUPTS))
    async with client.live.connect(model=model, config=config) as session:
        await session.send_realtime_input(text=' '.join(
            f'Item {number}. This item records an inspection of the factory conveyor.' for number in range(1,33)))
        started = None
        feeder = None
        try:
            async for message in session.receive():
                content = message.server_content
                if not content:
                    continue
                if started is None and content.model_turn and any(part.inline_data for part in content.model_turn.parts):
                    started = perf_counter()
                    feeder = asyncio.create_task(speak(session))
                if content.interrupted and started is not None:
                    print(f'TESTED: provider interruption observed {elapsed(started)} after synthetic input scheduling.')
                    return
                if content.turn_complete:
                    break
        finally:
            if feeder:
                feeder.cancel()
                await asyncio.gather(feeder, return_exceptions=True)
    raise ProbeFailure('The provider did not emit interrupted during the overlap.')


if __name__ == '__main__':
    arguments = parser(__doc__)
    arguments.add_argument('--wav', type=Path, default=ROOT/'.tools/p008-5-correction.wav')
    raise SystemExit(run(probe, arguments.parse_args()))
