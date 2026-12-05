"""Authoritative session context used by future voice adapters."""
from datetime import timedelta

from ..errors import Problem, missing
from ..security.identity import load_actor
from .actions import new_id
from .inventory import active, asset


class Contexts:
    def __init__(self, store, clock):
        self.store = store
        self.clock = clock

    def current(self, actor, session_id, expected_version, *, reader=None, input_id=None, allow_expired_input=False):
        reader = reader if reader is not None else self.store
        principal = load_actor(reader, actor.uid)
        row = reader.get("voice_sessions", session_id)
        if not row or row["owner_uid"] != principal.uid or row["plant_id"] not in principal.plant_ids:
            raise missing()
        if (row["status"] != "active" or row["expires_at"] <= self.clock() or
                (expected_version is not None and row["context_version"] != expected_version)):
            raise Problem(409, "STALE_CONTEXT", "Refresh the conversation against the current equipment.")
        if expected_version is None and not input_id:
            raise Problem(409, "STALE_CONTEXT", "A voice input guard is required.")
        if input_id and row.get('voice_input_id') != input_id:
            raise Problem(409, "STALE_CONTEXT", "The voice turn is no longer active.")
        recoverable = allow_expired_input and row.get('voice_input_id') and row['voice_input_expires_at'] <= self.clock()
        if (row.get("input_pending") or row.get('voice_input_id')) and not input_id and not recoverable:
            raise Problem(409, "CONTEXT_PENDING", "Wait for the current conversation input to resolve.")
        return principal, row

    def remember(self, actor, session_id, expected_version, details, *, input_id=None):
        def save(tx):
            _, row = self.current(actor, session_id, expected_version, reader=tx, input_id=input_id)
            tx.update("voice_sessions", session_id, {"agent_context": {**row.get("agent_context", {}), **details},
                      "updated_at": self.clock(), "version": row["version"] + 1})
        self.store.atomic(save)

    def begin_voice(self, actor, session_id, expected_version, input_id, replace_input_id=None):
        def start(tx):
            principal = load_actor(tx, actor.uid)
            row = tx.get('voice_sessions', session_id)
            now = self.clock()
            if not row or row['owner_uid'] != principal.uid or row['plant_id'] not in principal.plant_ids:
                raise missing()
            if row['status'] != 'active' or row['expires_at'] <= now or row['context_version'] != expected_version:
                raise Problem(409, 'STALE_CONTEXT', 'Refresh the conversation before speaking.')
            if replace_input_id and row.get('voice_input_id') != replace_input_id:
                raise Problem(409, 'STALE_CONTEXT', 'The interrupted turn is no longer active.')
            if not replace_input_id and row.get('input_pending') and (not row.get('voice_input_id') or row['voice_input_expires_at'] > now):
                raise Problem(409, 'CONTEXT_PENDING', 'Another input is active for this conversation.')
            equipment = asset(tx, row['equipment_id'], row['plant_id'])
            if equipment.get('data_origin') != 'synthetic':
                raise Problem(403, 'EXTERNAL_SCOPE_DENIED', 'The voice gateway accepts synthetic demo equipment only.')
            tx.update('voice_sessions', session_id, {'input_pending': True, 'voice_input_id': input_id,
                      'voice_input_expires_at': now + timedelta(minutes=3), 'updated_at': now, 'version': row['version'] + 1})
            return row, equipment['asset_code']
        return self.store.atomic(start)

    def end_voice(self, session_id, input_id):
        def finish(tx):
            row = tx.get('voice_sessions', session_id)
            if row and row.get('voice_input_id') == input_id:
                tx.update('voice_sessions', session_id, {'input_pending': False, 'voice_input_id': None,
                          'voice_input_expires_at': None, 'updated_at': self.clock(), 'version': row['version'] + 1})
        self.store.atomic(finish)

    def open(self, actor, plant_id, equipment_id):
        key = new_id("session")
        now = self.clock()

        def create(tx):
            load_actor(tx,actor.uid).require_plant(plant_id)
            asset(tx,equipment_id,plant_id)
            tx.create("voice_sessions",key,{"owner_uid":actor.uid,"plant_id":plant_id,"equipment_id":equipment_id,
                "context_version":0,"input_pending":False,"status":"active","expires_at":now+timedelta(hours=1),
                "data_origin":"synthetic","schema_version":1,"created_at":now,"updated_at":now,"version":0})
            return key

        return self.store.atomic(create)

    def revise(self, actor, session_id, expected_version, equipment_id=None, *, quantity=None, input_pending=False,
               report=False, input_id=None, warehouse_id=None, plant_id=None, evidence=None):
        now = self.clock()

        def change(tx):
            principal = load_actor(tx,actor.uid)
            row = tx.get("voice_sessions",session_id)
            if not row or row["owner_uid"] != actor.uid or row["plant_id"] not in principal.plant_ids:
                raise missing()
            if row["status"] != "active" or row["expires_at"] <= now or row["context_version"] != expected_version:
                raise Problem(409,"STALE_CONTEXT","Refresh the conversation before changing equipment context.")
            if input_id and row.get('voice_input_id') != input_id:
                raise Problem(409, 'STALE_CONTEXT', 'The correction turn is no longer active.')
            if plant_id and plant_id != row['plant_id']:
                principal.require_plant(plant_id)
                raise Problem(409, 'PLANT_CONTEXT_REQUIRED', 'Select the new plant to open a scoped conversation.')
            resolved = equipment_id or row["equipment_id"]
            equipment = asset(tx,resolved,row["plant_id"])
            if input_id and equipment.get('data_origin') != 'synthetic':
                raise missing()
            if warehouse_id:
                warehouse = active(tx, 'warehouses', warehouse_id)
                if warehouse['plant_id'] != row['plant_id'] or warehouse.get('data_origin') != 'synthetic':
                    raise missing()
            memory = row.get('agent_context', {})
            previous = row.get('voice_correction', {})
            candidates = tx.query("pending_actions", session_id=session_id, owner_uid=principal.uid,
                                  plant_id=row["plant_id"], status="proposed") if report or quantity is not None else []
            drafts = [(key, action) for key, action in candidates
                      if action["context_version"] == expected_version and action["expires_at"] > now]
            draft_quantities = {action['intent']['quantity'] for _, action in drafts if 'quantity' in action.get('intent', {})}
            quantities = draft_quantities or {memory.get('quantity')}
            quantity_changed = quantity is not None and quantities != {quantity}
            draft_destinations = {intent.get('destination_warehouse_id') or intent.get('warehouse_id')
                                  for _, action in drafts if (intent := action.get('intent'))}
            destination_changed = warehouse_id is not None and (draft_destinations or {memory.get('warehouse_id')}) != {warehouse_id}
            version = expected_version+int(resolved != row["equipment_id"] or quantity_changed or destination_changed)
            invalidated = [key for key, _ in drafts] if report and version != expected_version else []
            fields = {"context_version":version,"equipment_id":resolved,"input_pending":bool(input_id) or input_pending,
                      "updated_at":now,"version":row["version"]+1}
            if version != expected_version:
                fields["agent_context"] = {key: value for key, value in {
                    'quantity':quantity, 'warehouse_id':warehouse_id}.items() if value is not None}
                if not input_id:
                    fields.update(voice_input_id=None, voice_input_expires_at=None)
                reason = 'equipment_changed' if resolved != row['equipment_id'] else 'quantity_changed' if quantity_changed else 'destination_changed'
                details = {'previous_version':expected_version, 'replacement_version':version,
                           'previous_equipment_id':row['equipment_id'], 'equipment_id':resolved, 'reason':reason}
                audit = {'actor_uid':principal.uid, 'actor_role':principal.role, 'plant_id':row['plant_id'],
                         'occurred_at':now, 'request_id':input_id or session_id, 'details':{**details,'session_id':session_id},
                         'schema_version':1, 'data_origin':'synthetic', 'outcome':'success'}
                tx.create('audit_logs', new_id('audit'), {**audit, 'event_type':'context_corrected'})
                for key, draft in drafts:
                    tx.update('pending_actions',key,{'status':'invalidated','failure_code':'STALE_CONTEXT',
                              'invalidation':details,'updated_at':now,'version':draft['version']+1})
                    tx.create('audit_logs',new_id('audit'),{**audit,'event_type':'action_invalidated','action_id':key})
                if input_id:
                    workflow_start = min((action.get('workflow', {}).get('started_at', now) for _, action in drafts),
                                         default=now)
                    fields['voice_correction'] = {**details, 'turn_id':input_id, 'invalidated_ids':invalidated,
                        'started_at':min(previous.get('started_at', now), workflow_start),
                        'count':previous.get('count', 0)+1, 'invalidated_count':previous.get('invalidated_count', 0)+len(invalidated),
                        'timeline': [event for _, action in drafts for event in action.get('workflow', {}).get('timeline', [])][-24:],
                        **(evidence or {})}
                else:
                    fields['voice_correction'] = {}
            elif row.get('voice_input_id'):
                fields['input_pending'] = True
            tx.update("voice_sessions",session_id,fields)
            return (version, invalidated) if report else version

        return self.store.atomic(change)
