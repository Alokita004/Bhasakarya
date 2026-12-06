"""Deterministic provider for authenticated zero-traffic admission verification."""

import asyncio
from contextlib import asynccontextmanager

from google.genai import types

from ..agents.providers import GeminiProvider
from ..agents.tools import VOICE_CORRECTION


class CorrectionProbeProvider:
    send_tools = staticmethod(GeminiProvider.send_tools)

    def __init__(self, scenario):
        self.scenario = scenario

    @asynccontextmanager
    async def session(self, *, correction, **options):
        yield ProbeTurn(self.scenario, correction)


class ProbeTurn:
    def __init__(self, scenario, correction):
        self.scenario = scenario
        self.correction = correction
        self.input_ended = asyncio.Event()
        self.interrupted = asyncio.Event()
        self.replied = asyncio.Queue()

    async def send_realtime_input(self, *, activity_end=None, **options):
        if activity_end is not None:
            if self.input_ended.is_set():
                self.interrupted.set()
            self.input_ended.set()

    async def send_tool_response(self, *, function_responses):
        self.replied.put_nowait(function_responses[0].response['result'])

    @staticmethod
    def call(name, args):
        return types.LiveServerMessage(tool_call=types.LiveServerToolCall(function_calls=[
            types.FunctionCall(id=name, name=name, args=args),
        ]))

    async def receive(self):
        await self.input_ended.wait()
        if self.correction:
            args = self.scenario.model_dump()
            yield self.call(VOICE_CORRECTION, args)
            await asyncio.sleep(0.05)
            yield types.LiveServerMessage(server_content=types.LiveServerContent(
                input_transcription=types.Transcription(text=f'Correction, {self.scenario.asset_code}, quantity {self.scenario.quantity}.',
                                                         finished=True)))
            if (await self.replied.get())['ok']:
                yield self.call('get_equipment_details', {})
                await self.replied.get()
                yield self.call('prepare_work_order', {'issue': 'P011.2.3 deterministic correction verification',
                                                       'priority': 'routine'})
                await self.replied.get()
        yield types.LiveServerMessage(server_content=types.LiveServerContent(model_turn=types.Content(parts=[
            types.Part(inline_data=types.Blob(mime_type='audio/pcm;rate=24000', data=bytes([1, 0]) * 320)),
        ]), turn_complete=self.correction))
        if not self.correction:
            await self.interrupted.wait()
            yield types.LiveServerMessage(server_content=types.LiveServerContent(interrupted=True))
