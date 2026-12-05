"""Short-lived single-use capabilities for the local WebSocket process."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from secrets import token_urlsafe

from ..errors import Problem
from ..security.identity import Actor


@dataclass(frozen=True)
class Grant:
    actor: Actor
    plant_id: str
    session_id: str
    context_version: int
    origin: str
    expires_at: datetime
    token_expires_at: datetime


def now():
    return datetime.now(timezone.utc)


@dataclass
class VoiceTickets:
    grants: dict[str, Grant] = field(default_factory=dict)
    active: set[str] = field(default_factory=set)

    def issue(self, actor, command, origin, token_expiry):
        current = now()
        self.grants = {key: grant for key, grant in self.grants.items() if grant.expires_at > current}
        if len(self.grants) >= 64 or sum(grant.actor.uid == actor.uid for grant in self.grants.values()) >= 3:
            raise Problem(429, 'VOICE_RATE_LIMIT', 'Wait before requesting another voice ticket.')
        expires = min(token_expiry, current + timedelta(seconds=30))
        if expires <= current:
            raise Problem(401, 'TOKEN_EXPIRED', 'Sign in again to open voice.')
        ticket = token_urlsafe(32)
        self.grants[sha256(ticket.encode()).hexdigest()] = Grant(actor, command.plant_id, command.session_id,
            command.context_version, origin, expires, token_expiry)
        return {'ticket': ticket, 'expires_at': expires}

    def consume(self, ticket, origin):
        key = sha256(ticket.encode()).hexdigest()
        grant = self.grants.get(key)
        if grant is None or grant.origin != origin or grant.expires_at <= now():
            raise Problem(401, 'VOICE_TICKET_INVALID', 'The voice ticket is invalid, expired, or already used.')
        del self.grants[key]
        if grant.actor.uid in self.active or len(self.active) >= 6:
            raise Problem(429, 'VOICE_RATE_LIMIT', 'A voice connection is already active or capacity is full.')
        self.active.add(grant.actor.uid)
        return grant
