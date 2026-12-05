"""Coordinates a typed turn without giving model text authority over facts or actions."""

import asyncio
from functools import partial

from starlette.concurrency import run_in_threadpool

from ..errors import Problem
from ..models.agent import AgentResult
from ..services.inventory import asset
from .providers import GeminiProvider, MockProvider
from .tools import AgentTools

TEXT = {
    'en-IN': ('Review the verified results below.', 'Please specify the equipment question, part, or quantity.',
              'The proposal needs your explicit confirmation.', 'The agent operation could not complete. Review any verified results below.'),
    'hi-IN': ('सत्यापित जानकारी नीचे देखें।', 'उपकरण का सवाल, पार्ट या मात्रा बताइए।',
              'इस प्रस्ताव के लिए आपकी स्पष्ट पुष्टि ज़रूरी है।', 'एजेंट का काम पूरा नहीं हुआ। सत्यापित जानकारी नीचे देखें।'),
    'hinglish': ('Verified results neeche dekhiye.', 'Equipment ka sawaal, part ya quantity bataiye.',
                 'Is proposal ke liye aapki explicit confirmation chahiye.', 'Agent operation poora nahi hua. Verified results neeche dekhiye.'),
}


class EnterpriseAgent:
    def __init__(self, settings):
        self.name = settings.agent_provider
        self.provider = (GeminiProvider(settings.gemini_api_key, settings.gemini_model or 'gemini-4-live')
                         if self.name == 'gemini_live' else MockProvider())
        self.slots = asyncio.Semaphore(3)

    async def turn(self, services, actor, session_id, command, request_id):
        tools = AgentTools(services, actor, session_id, command, request_id, external=self.name == 'gemini_live')

        def prompt():
            _, context = tools.current()
            row = asset(services.store, context['equipment_id'], context['plant_id'])
            tools._assert_synthetic(row)
            remembered = context.get('agent_context', {})
            return {'equipment_code': row['asset_code'], 'plant_id': context['plant_id'], 'locale': command.locale,
                    'request': command.text, 'allow_proposal': command.allow_proposal,
                    'previous_part_id': remembered.get('part_id'), 'previous_quantity': remembered.get('quantity')}

        data = await run_in_threadpool(prompt)
        error_code = None

        async def dispatch(name, args):
            operation = asyncio.create_task(run_in_threadpool(tools.dispatch, name, args))
            try:
                return await asyncio.wait_for(asyncio.shield(operation), timeout=12)
            except TimeoutError:
                # Resolve any in-flight transactional result before publishing the turn snapshot.
                await operation
                raise Problem(503, 'AGENT_TOOL_TIMEOUT', 'The tool exceeded its deadline.') from None
            except asyncio.CancelledError:
                await operation
                raise

        try:
            async with asyncio.timeout(50), self.slots:
                await self.provider.respond(data, dispatch)
        except TimeoutError:
            error_code = 'AGENT_TIMEOUT'
        except Problem as error:
            error_code = error.code
        if error_code:
            tools.emit('operation_failed', code=error_code)

        # A late reply cannot reattach evidence or proposals to a corrected context.
        await run_in_threadpool(partial(services.contexts.remember, actor, session_id, command.context_version, tools.memory))
        verified, clarify, confirmation, failure = TEXT[command.locale]
        useful = any(event.kind != 'operation_failed' for event in tools.events)
        if error_code or (tools.events and not useful):
            message = failure
        elif tools.proposal and tools.proposal.status == 'proposed':
            message = confirmation
        else:
            message = verified if useful else clarify
        return AgentResult(provider=self.name, context_version=command.context_version, message=message,
                           events=tools.events, citations=list(tools.citations.values()), inventory=tools.rows,
                           decision=tools.decision, proposal=tools.proposal, error_code=error_code,
                           observations=tools.observations)
