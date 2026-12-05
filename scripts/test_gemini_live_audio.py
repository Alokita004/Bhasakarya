"""Send one short PCM speech sample and verify native audio and transcription."""

import asyncio
from pathlib import Path
from time import perf_counter
import wave

from google.genai import types

from gemini_probe import ROOT, ProbeFailure, elapsed, live_config, parser, run

INPUT_RATE = 16_000
OUTPUT_RATE = 24_000
MAX_SECONDS = 8
CHUNK_FRAMES = 640


def read_pcm(path):
    try:
        with wave.open(str(path), "rb") as audio:
            if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) != (1, 2, INPUT_RATE):
                raise ProbeFailure("Input must be mono, signed 16-bit PCM WAV at 16000 Hz.")
            frames = audio.getnframes()
            if not 0 < frames <= MAX_SECONDS * INPUT_RATE:
                raise ProbeFailure("Input must be between one audio frame and eight seconds.")
            data = audio.readframes(frames)
    except (OSError, wave.Error, EOFError) as error:
        raise ProbeFailure("Could not read the local test WAV.") from error
    if len(data) != frames * 2 or not any(data):
        raise ProbeFailure("Input WAV is truncated or silent.")
    return data


async def probe(client, model, args):
    pcm = read_pcm(args.wav)
    if args.output.exists():
        raise ProbeFailure("Output already exists. Select a new WAV path with --output.")
    print(f"Input: 16000 Hz, mono PCM16, {len(pcm) / (2 * INPUT_RATE):.2f} seconds.")
    config = live_config(input_audio_transcription={}, output_audio_transcription={})
    started = perf_counter()
    audio = bytearray()
    heard = []
    replied = []
    complete = False
    async with client.live.connect(model=model, config=config) as session:
        print(f"Live connected in {elapsed(started)}.")
        for offset in range(0, len(pcm), CHUNK_FRAMES * 2):
            chunk = pcm[offset:offset + CHUNK_FRAMES * 2]
            await session.send_realtime_input(audio=types.Blob(data=chunk, mime_type="audio/pcm;rate=16000"))
            await asyncio.sleep(len(chunk) / (2 * INPUT_RATE))
        sent = perf_counter()
        await session.send_realtime_input(audio_stream_end=True)
        async for message in session.receive():
            content = message.server_content
            if not content:
                continue
            if content.input_transcription and content.input_transcription.text:
                heard.append(content.input_transcription.text)
            if content.output_transcription and content.output_transcription.text:
                replied.append(content.output_transcription.text)
            parts = content.model_turn.parts if content.model_turn else None
            for part in parts or []:
                blob = part.inline_data
                if not blob or not blob.data:
                    continue
                mime = (blob.mime_type or "").lower().replace(" ", "")
                if mime not in {"audio/pcm", "audio/pcm;rate=24000"} or len(blob.data) % 2:
                    raise ProbeFailure("Returned audio did not match the expected PCM16 format.")
                if not audio:
                    print(f"First returned audio received {elapsed(sent)} after the end-of-input signal started.")
                audio.extend(blob.data)
            complete = complete or bool(content.turn_complete)
    print("Live session closed cleanly.")
    print(f"Transcription received: input={bool(''.join(heard).strip())}, output={bool(''.join(replied).strip())}.")
    if not complete or not audio or not any(audio):
        raise ProbeFailure("No completed turn with non-silent native audio was observed.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("xb") as stream, wave.open(stream, "wb") as wav:
        wav.setparams((1, 2, OUTPUT_RATE, 0, "NONE", "not compressed"))
        wav.writeframes(audio)
    print(f"TESTED: output PCM16, mono, {OUTPUT_RATE} Hz, {len(audio) / (2 * OUTPUT_RATE):.2f} seconds. WAV saved locally.")
    if not ''.join(heard).strip() or not ''.join(replied).strip():
        raise ProbeFailure("Native audio returned, but one or both requested transcripts were absent.")
    if args.expect_heard and args.expect_heard.casefold() not in ''.join(heard).casefold():
        raise ProbeFailure("The input transcription did not contain the expected speech marker.")
    print("TESTED: uploaded speech and both transcription streams verified.")


if __name__ == "__main__":
    arguments = parser(__doc__)
    arguments.add_argument("--wav", type=Path, default=ROOT / ".tools/gemini-live-input.wav")
    arguments.add_argument("--output", type=Path, default=ROOT / ".tools/gemini-live-output.wav")
    arguments.add_argument("--expect-heard", help="Optional phrase expected in the input transcript.")
    raise SystemExit(run(probe, arguments.parse_args()))
