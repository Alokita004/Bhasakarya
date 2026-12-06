from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .agents.enterprise import EnterpriseAgent
from .config import Settings
from .db.repository import KEY, FirestoreStore, Store
from .errors import Problem
from .security.identity import Actor, FirebaseIdentity, load_actor
from .services.actions import Actions
from .services.context import Contexts
from .services.inventory import Inventory
from .services.knowledge import Knowledge
from .ws.tickets import VoiceTickets


def utc_now():
    return datetime.now(timezone.utc)


@dataclass
class Services:
    settings: Settings
    store: Store
    identity: FirebaseIdentity
    clock: object = utc_now

    def __post_init__(self):
        self.inventory = Inventory(timedelta(hours=self.settings.inventory_max_age_hours))
        self.actions = Actions(self.store,self.inventory,self.clock)
        self.contexts = Contexts(self.store,self.clock)
        self.knowledge = Knowledge(self.settings.knowledge_path,self.store)
        self.agent = EnterpriseAgent(self.settings)
        self.voice_tickets = VoiceTickets(self.store, max_active=1 if self.settings.mode == 'cloud' else 6)

    @classmethod
    def open(cls, settings):
        store = FirestoreStore.open(settings)
        try:
            return cls(settings,store,FirebaseIdentity(settings))
        except Exception:
            store.close()
            raise

    def close(self):
        try:
            self.identity.close()
        finally:
            self.store.close()


def get_services(request: Request):
    return request.app.state.services


ServicesDep = Annotated[Services, Depends(get_services)]
bearer = HTTPBearer(auto_error=False)


def authenticate(request: Request, services: ServicesDep,
                 credential: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if not credential:
        raise Problem(401,"AUTH_REQUIRED","A Firebase bearer token is required.")
    if len(credential.credentials) > 8192:
        raise Problem(401,"INVALID_TOKEN","A valid Firebase ID token is required.")
    uid = services.identity.verify(credential.credentials)
    if not isinstance(uid,str) or not KEY.fullmatch(uid):
        raise Problem(401,"INVALID_TOKEN","The token identity is invalid.")
    limits = getattr(request.app.state, "public_limits", None)
    if limits and not limits.accept(uid, mutation=request.method in {"POST", "PATCH"}):
        raise Problem(429, "RATE_LIMITED", "Too many requests. Try again in a minute.")
    return load_actor(services.store,uid)


ActorDep = Annotated[Actor, Depends(authenticate)]
