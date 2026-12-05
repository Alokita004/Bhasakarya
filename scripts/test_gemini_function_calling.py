"""Prove a Live tool call and response round-trip with a read-only synthetic fixture."""

import re
from secrets import SystemRandom
from time import perf_counter

from google.genai import types

from gemini_probe import ProbeFailure, elapsed, live_config, parser, run

TOOL = "lookup_test_equipment"


async def probe(client, model, args):
    declaration = types.FunctionDeclaration(
        name=TOOL, description="Read the synthetic test record and its verification phrase.",
        behavior=types.Behavior.BLOCKING,
        parameters_json_schema={
            "type": "object", "properties": {"asset_code": {"type": "string", "enum": ["C-07"]}},
            "required": ["asset_code"], "additionalProperties": False,
        },
    )
    config = live_config(tools=[types.Tool(function_declarations=[declaration])], output_audio_transcription={})
    phrase = " ".join(SystemRandom().sample(["orchid", "lantern", "velvet", "maple", "pebble", "willow"], 2))
    transcript = []
    called = complete = False
    result_sent = 0.0
    start = perf_counter()
    async with client.live.connect(model=model, config=config) as session:
        print(f"Live connected in {elapsed(start)}.")
        await session.send_realtime_input(text=(
            "Call lookup_test_equipment once with asset_code C-07. "
            "After receiving its result, say the verification_phrase exactly."
        ))
        async for message in session.receive():
            if message.tool_call:
                calls = message.tool_call.function_calls or []
                if called or len(calls) != 1:
                    raise ProbeFailure("Expected exactly one tool call.")
                call = calls[0]
                if call.name != TOOL or call.args != {"asset_code": "C-07"} or not call.id:
                    raise ProbeFailure("Gemini returned an unexpected function name, arguments, or call ID.")
                await session.send_tool_response(function_responses=types.FunctionResponse(
                    id=call.id, name=TOOL,
                    response={"asset_code": "C-07", "data_origin": "synthetic", "verification_phrase": phrase},
                ))
                result_sent = perf_counter()
                called = True
                print(f"TESTED: validated the read-only tool call and returned its result in {elapsed(start)}.")
            content = message.server_content
            if content and called:
                if content.output_transcription and content.output_transcription.text:
                    transcript.append(content.output_transcription.text)
                complete = complete or bool(content.turn_complete)
    spoken = " ".join(re.findall(r"[a-z]+", "".join(transcript).casefold()))
    if not called or not complete or f" {phrase} " not in f" {spoken} ":
        raise ProbeFailure(f"Verification phrase missing from a completed reply (transcript chunks: {len(transcript)}).")
    print(f"TESTED: completed reply used the tool result in {elapsed(result_sent)} after submission. Session closed cleanly.")


if __name__ == "__main__":
    raise SystemExit(run(probe, parser(__doc__).parse_args()))
