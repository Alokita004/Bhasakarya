"""Transactional admission for short-lived voice tickets and connection leases."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from secrets import token_urlsafe

from ..config import JUDGE_VOICE_UID, RECORDING_VOICE_UID
from ..db.repository import Store
from ..errors import Problem
from ..security.identity import Actor, load_actor

COLLECTION = 'voice_admission'
DOCUMENT = 'gateway'
SESSION_SECONDS = 180
LEASE_SECONDS = 40
FINAL_RELEASE_BUDGET = 'p011-2-4-live-budget'
JUDGE_BUDGET = 'hackathon-judge-live-budget'
JUDGE_ATTEMPT_LIMIT = 20


@dataclass(frozen=True)
class Grant:
    actor: Actor
    plant_id: str
    session_id: str
    context_version: int
    lease_id: str
    lease_expires_at: datetime
    renewal_deadline: datetime


def now():
    return datetime.now(timezone.utc)


def active_entries(entries, current):
    return {key: value for key, value in entries.items() if value['expires_at'] > current}


def save(tx, row, tickets, leases):
    data = {'tickets': tickets, 'leases': leases}
    if row is None:
        tx.create(COLLECTION, DOCUMENT, data)
    else:
        tx.update(COLLECTION, DOCUMENT, data)


def judge_budget(tx, actor, plant_id):
    if actor.role != 'technician' or plant_id != 'plant-a':
        raise Problem(403, 'FORBIDDEN', 'Judge voice requires the Plant A Technician assignment.')
    budget = tx.get(COLLECTION, JUDGE_BUDGET)
    if not budget or budget.get('enabled') is not True:
        raise Problem(403, 'FORBIDDEN', 'Judge voice is unavailable.')
    attempts = budget.get('attempts')
    if type(attempts) is not int or not 0 <= attempts < JUDGE_ATTEMPT_LIMIT:
        raise Problem(429, 'VOICE_TRIAL_LIMIT', 'The judge voice allowance is exhausted or unavailable.')
    recording = tx.get(COLLECTION, FINAL_RELEASE_BUDGET)
    if not recording or (recording.get('recording_open') is True and recording.get('attempts') != 3):
        raise Problem(429, 'VOICE_TRIAL_LIMIT', 'Voice is reserved for the operator recording. Please try later.')
    return attempts


@dataclass(frozen=True)
class VoiceTickets:
    store: Store
    max_active: int

    def issue(self, actor, command, origin, token_expiry):
        ticket = token_urlsafe(32)
        key = sha256(ticket.encode()).hexdigest()

        def reserve(tx):
            current = now()
            expires = min(token_expiry, current + timedelta(seconds=30))
            if expires <= current:
                raise Problem(401, 'TOKEN_EXPIRED', 'Sign in again to open voice.')
            if actor.uid == JUDGE_VOICE_UID:
                judge_budget(tx, actor, command.plant_id)
            row = tx.get(COLLECTION, DOCUMENT)
            state = row or {}
            tickets = active_entries(state.get('tickets', {}), current)
            leases = active_entries(state.get('leases', {}), current)
            if len(tickets) >= 64 or sum(entry['uid'] == actor.uid for entry in tickets.values()) >= 3:
                raise Problem(429, 'VOICE_RATE_LIMIT', 'Wait before requesting another voice ticket.')
            tickets[key] = {
                'uid': actor.uid, 'plant_id': command.plant_id, 'session_id': command.session_id,
                'context_version': command.context_version, 'origin': origin,
                'expires_at': expires, 'token_expires_at': token_expiry,
            }
            save(tx, row, tickets, leases)
            return expires

        return {'ticket': ticket, 'expires_at': self.store.atomic(reserve)}

    def consume(self, ticket, origin, expected_uid=None):
        key = sha256(ticket.encode()).hexdigest()

        def claim(tx):
            current = now()
            row = tx.get(COLLECTION, DOCUMENT) or {}
            tickets = active_entries(row.get('tickets', {}), current)
            entry = tickets.get(key)
            if not entry or entry['origin'] != origin or (expected_uid is not None and entry['uid'] != expected_uid):
                raise Problem(401, 'VOICE_TICKET_INVALID', 'The voice ticket is invalid, expired, or already used.')
            actor = load_actor(tx, entry['uid'])
            actor.require_plant(entry['plant_id'])
            if actor.uid == JUDGE_VOICE_UID:
                judge_budget(tx, actor, entry['plant_id'])
            leases = active_entries(row.get('leases', {}), current)
            del tickets[key]
            if actor.uid in leases or len(leases) >= self.max_active:
                save(tx, row, tickets, leases)
                return None
            expires = min(entry['token_expires_at'], current + timedelta(seconds=SESSION_SECONDS))
            renewal_deadline = min(expires, current + timedelta(seconds=LEASE_SECONDS))
            leases[actor.uid] = {'id': key, 'expires_at': renewal_deadline}
            save(tx, row, tickets, leases)
            return Grant(actor, entry['plant_id'], entry['session_id'], entry['context_version'], key,
                         expires, renewal_deadline)

        grant = self.store.atomic(claim)
        if grant is None:
            raise Problem(429, 'VOICE_RATE_LIMIT', 'A voice connection is already active or capacity is full.')
        return grant

    def renew(self, grant):
        def extend(tx):
            current = now()
            row = tx.get(COLLECTION, DOCUMENT) or {}
            leases = active_entries(row.get('leases', {}), current)
            lease = leases.get(grant.actor.uid)
            if not lease or lease['id'] != grant.lease_id or grant.lease_expires_at <= current:
                raise Problem(401, 'VOICE_TICKET_INVALID', 'The voice connection lease is unavailable.')
            lease['expires_at'] = min(grant.lease_expires_at, current + timedelta(seconds=LEASE_SECONDS))
            tx.update(COLLECTION, DOCUMENT, {'leases': leases})
            return lease['expires_at']

        return self.store.atomic(extend)

    def reserve_trial_connection(self, grant):
        def reserve(tx):
            row = tx.get(COLLECTION, DOCUMENT) or {}
            lease = row.get('leases', {}).get(grant.actor.uid)
            if not lease or lease['id'] != grant.lease_id or lease['expires_at'] <= now():
                raise Problem(401, 'VOICE_TICKET_INVALID', 'The voice connection lease is unavailable.')
            if grant.actor.uid == JUDGE_VOICE_UID:
                actor = load_actor(tx, grant.actor.uid)
                actor.require_plant(grant.plant_id)
                attempts = judge_budget(tx, actor, grant.plant_id)
                tx.update(COLLECTION, JUDGE_BUDGET, {'attempts': attempts + 1})
                return
            if grant.actor.uid != RECORDING_VOICE_UID:
                raise Problem(403, 'FORBIDDEN', 'This employee is outside the approved voice trial.')
            budget_id = FINAL_RELEASE_BUDGET
            budget = tx.get(COLLECTION, budget_id)
            attempts = budget['attempts'] if budget else 0
            limit = 3 if budget and budget.get('recording_open') is True else 2
            if attempts >= limit:
                raise Problem(429, 'VOICE_TRIAL_LIMIT', 'The controlled live session allowance is exhausted.')
            if budget is None:
                tx.create(COLLECTION, budget_id, {'attempts': 1, 'recording_open': False})
            else:
                tx.update(COLLECTION, budget_id, {'attempts': attempts + 1})

        self.store.atomic(reserve)

    def release(self, grant):
        def release_matching(tx):
            row = tx.get(COLLECTION, DOCUMENT)
            if row is None or row['leases'].get(grant.actor.uid, {}).get('id') != grant.lease_id:
                return
            current = now()
            leases = active_entries(row['leases'], current)
            leases.pop(grant.actor.uid, None)
            save(tx, row, active_entries(row['tickets'], current), leases)

        self.store.atomic(release_matching)
