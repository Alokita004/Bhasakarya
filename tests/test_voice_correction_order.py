import asyncio
from contextlib import aclosing

from google.genai import types
import pytest

from backend.app.agents.tools import VOICE_CORRECTION
from backend.app.ws.voice import correction_order


@pytest.mark.parametrize('mode', ['late_transcript', 'cancelled', 'missing'])
def test_correction_waits_for_evidence_without_accepting_cancelled_calls(monkeypatch, mode):
    monkeypatch.setattr('backend.app.ws.voice.CORRECTION_TRANSCRIPT_SECONDS', 0.05)

    class Tools:
        transcript = ''

        def needs_correction_transcript(self, arguments):
            return arguments['asset_code'] not in self.transcript

    class Session:
        async def receive(self):
            yield types.LiveServerMessage(tool_call=types.LiveServerToolCall(function_calls=[
                types.FunctionCall(id='correction', name=VOICE_CORRECTION, args={'asset_code': 'C-08'}),
            ]))
            if mode == 'missing':
                await asyncio.Event().wait()
            elif mode == 'cancelled':
                yield types.LiveServerMessage(
                    tool_call_cancellation=types.LiveServerToolCallCancellation(ids=['correction']))
            else:
                await asyncio.sleep(0)
                yield types.LiveServerMessage(server_content=types.LiveServerContent(
                    input_transcription=types.Transcription(text='Correction, C-08', finished=True)))

    async def run():
        tools = Tools()
        async with aclosing(correction_order(Session(), tools, asyncio.Event())) as messages:
            first = await anext(messages)
            assert (first.tool_call is None) == (mode == 'cancelled')
            assert (tools.transcript == 'Correction, C-08') == (mode == 'late_transcript')
            if mode == 'late_transcript':
                await anext(messages)
                assert tools.transcript == 'Correction, C-08'

    asyncio.run(run())
