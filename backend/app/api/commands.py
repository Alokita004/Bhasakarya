from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Request
from fastapi.responses import JSONResponse, Response

from ..dependencies import ActorDep, ServicesDep
from ..errors import Problem
from ..agents.acknowledgement import render
from ..models.agent import AgentConfiguration, AgentInput, AgentResult, ContextChange, Locale
from ..models.contracts import Action, Cancel, Confirm, Id, Proposal, Review, ContextProfile, OpenContext, ReviseContext

router = APIRouter()
Key = Annotated[str | None, Header(alias="Idempotency-Key")]


@router.post('/actions/{action_id}/voice-ack', response_class=Response,
             responses={200: {'content': {'audio/wav': {'schema': {'type':'string','format':'binary'}}}}})
async def voice_ack(action_id: Id, actor: ActorDep, services: ServicesDep, locale: Locale = 'en-IN'):
    if services.settings.voice_cloud_trial == 'live':
        raise Problem(503, 'VOICE_UNAVAILABLE', 'Use the confirmed receipt in the workspace.')
    return Response(await render(services, actor, action_id, locale), media_type='audio/wav',
                    headers={'Cache-Control':'no-store'})


@router.post("/contexts",response_model=ContextProfile,status_code=201)
def open_context(command: OpenContext, actor: ActorDep, services: ServicesDep):
    session_id = services.contexts.open(actor,command.plant_id,command.equipment_id)
    return {"session_id":session_id,"context_version":0,"equipment_id":command.equipment_id}


@router.patch("/contexts/{session_id}",response_model=ContextChange)
def revise_context(session_id: Id, command: ReviseContext, actor: ActorDep, services: ServicesDep):
    revision, invalidated = services.contexts.revise(actor,session_id,command.context_version,command.equipment_id,
                                                    quantity=command.quantity,report=True)
    event = {"occurred_at":services.clock(), "context_version":revision}
    events = [] if revision == command.context_version else [{**event, "kind":"context_corrected"}]
    events.extend({**event, "kind":"action_invalidated", "action_id":key} for key in invalidated)
    return {"session_id":session_id,"context_version":revision,"equipment_id":command.equipment_id,"events":events}


@router.get("/agent/config", response_model=AgentConfiguration)
def agent_config(actor: ActorDep, services: ServicesDep):
    return {"provider": services.agent.name,
            "voice_enabled": services.agent.name == 'gemini_live' and services.settings.voice_allowed(actor.uid)}


@router.post("/contexts/{session_id}/agent-turns", response_model=AgentResult, response_model_exclude_none=True)
async def agent_turn(session_id: Id, command: AgentInput, request: Request, actor: ActorDep, services: ServicesDep):
    if services.settings.voice_cloud_trial == 'live':
        raise Problem(503, 'VOICE_UNAVAILABLE', 'Use the voice connection for the bounded Gemini trial.')
    return await services.agent.turn(services, actor, session_id, command, request.state.request_id)


def execute(request, key, operation, *args):
    if key is None:
        raise Problem(400,"IDEMPOTENCY_KEY_REQUIRED","Supply an Idempotency-Key UUID.")
    try:
        key = str(UUID(key))
    except ValueError as error:
        raise Problem(400,"INVALID_REQUEST","Idempotency-Key must be a UUID.") from error
    status, body = operation(*args,key,request.state.request_id)
    if status < 400:
        body = Action.model_validate(body).model_dump(mode="json",exclude_none=True)
    return JSONResponse(body,status_code=status)


@router.post("/actions",response_model=Action,status_code=201)
def propose(command: Proposal, request: Request, actor: ActorDep, services: ServicesDep, key: Key = None):
    return execute(request,key,services.actions.propose,actor,command)


@router.post("/actions/{action_id}/confirm",response_model=Action,responses={202:{"model":Action}})
def confirm(action_id: Id, command: Confirm, request: Request, actor: ActorDep, services: ServicesDep, key: Key = None):
    return execute(request,key,services.actions.transition,actor,action_id,"confirm",command)


@router.post("/actions/{action_id}/cancel",response_model=Action)
def cancel(action_id: Id, request: Request, actor: ActorDep, services: ServicesDep,
           command: Cancel | None = None, key: Key = None):
    return execute(request,key,services.actions.transition,actor,action_id,"cancel",command or Cancel())


@router.post("/actions/{action_id}/approval",response_model=Action)
def review(action_id: Id, command: Review, request: Request, actor: ActorDep, services: ServicesDep, key: Key = None):
    return execute(request,key,services.actions.transition,actor,action_id,"review",command)
