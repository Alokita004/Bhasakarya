"""Confirmed business commands and durable, atomic outcomes."""
import hashlib
import json
import secrets
from datetime import timedelta

from fastapi.encoders import jsonable_encoder
from pydantic import ValidationError

from ..errors import Problem, missing
from ..models.contracts import INPUTS
from ..security.identity import load_actor
from .inventory import active, asset

TARGETS = {
    "work_order":("work_orders","work-orders","open"),
    "stock_reservation":("stock_reservations","reservations","active"),
    "stock_transfer":("transfer_requests","transfers","requested"),
    "procurement":("procurement_requests","procurement-requests","requested"),
}
RECORD_FIELDS = {
    "work_order":("equipment_id","issue","priority","source_ticket_id"),
    "stock_reservation":("equipment_id","warehouse_id","part_id","quantity","work_order_id"),
    "stock_transfer":("equipment_id","destination_warehouse_id","part_id","quantity","lines"),
    "procurement":("equipment_id","warehouse_id","part_id","quantity","reason","supplier_id"),
}
ACTION_FIELDS = (
    "owner_uid","kind","plant_id","payload","payload_hash","status","context_version","session_id",
    "approval_required","expires_at","failure_code","data_origin","workflow",
)


def digest(value):
    return hashlib.sha256(json.dumps(jsonable_encoder(value),sort_keys=True,separators=(",",":")).encode()).hexdigest()


def state_conflict():
    return Problem(409, "STATE_CONFLICT", "The action cannot make that transition.")


def action_error(code, message, status=409):
    return Problem(status,code,message)


def new_id(prefix):
    return prefix + "-" + secrets.token_hex(16)


def receipt(action_id, record_id, kind, row):
    return {"action_id":action_id,"record_id":record_id,"kind":kind,
            "record_status":row.get("initial_status", TARGETS[kind][2]),"committed_at":row["created_at"],
            "record_url":f"/api/v1/{TARGETS[kind][1]}/{record_id}","data_origin":row["data_origin"]}


def action_view(key, row, reader=None, now=None):
    result = {"id":key, **{field:row[field] for field in ACTION_FIELDS if field in row}}
    if now and row["status"] in {"proposed","awaiting_approval"} and row["expires_at"] <= now:
        result["status"] = "expired"
    elif now and reader and row["status"] == "proposed" and row.get("session_id"):
        session = reader.get("voice_sessions",row["session_id"])
        if (not session or session["status"] != "active" or session["expires_at"] <= now
                or session["context_version"] != row["context_version"]):
            result.update(status="invalidated",failure_code="STALE_CONTEXT")
    if "receipt" in row:
        result["receipt"] = row["receipt"]
    elif reader and row["status"] == "succeeded" and row.get("record_id"):
        record = reader.get(TARGETS[row["kind"]][0],row["record_id"])
        if record:
            result["receipt"] = receipt(key,row["record_id"],row["kind"],record)
    return result


def record_view(key, row, kind):
    return {"id":key,"kind":kind,
            **{field:row[field] for field in ("action_id","plant_id","status","requested_by","created_at","updated_at","data_origin")},
            "payload":{field:row[field] for field in RECORD_FIELDS[kind] if field in row}}


class Actions:
    def __init__(self, store, inventory, clock):
        self.store = store
        self.inventory = inventory
        self.clock = clock

    def normalize(self, tx, kind, plant, owner, raw, now):
        payload = INPUTS[kind].model_validate(raw).model_dump(exclude_none=True)
        if kind == "work_order":
            equipment = asset(tx,payload["equipment_id"],plant)
            if ticket_id := payload.get("source_ticket_id"):
                row = tx.get("maintenance_tickets",ticket_id)
                if not row or row["plant_id"] != plant or row["equipment_id"] != payload["equipment_id"]:
                    raise missing()
            if equipment["criticality"] == "critical":
                payload["priority"] = "critical"
            return payload, payload["priority"] == "critical"

        warehouse = payload.get("destination_warehouse_id") or payload["warehouse_id"]
        part = payload["part_id"]
        equipment = payload.get("equipment_id")
        primary = payload.get("primary_part_id")
        if primary and (not equipment or primary == part):
            raise action_error("VALIDATION_FAILED","A distinct primary part and equipment are required for substitution.",422)
        decision, snapshot = self.inventory.decide(tx,plant,warehouse,primary or part,payload["quantity"],equipment,now)
        recommendation = decision["recommendation"]
        if recommendation == "unknown":
            raise action_error("INSUFFICIENT_EVIDENCE","Required stock observations are unavailable or stale.",422)
        if recommendation == "escalate":
            raise action_error("ESCALATION_REQUIRED","This critical asset requires the site escalation procedure.",422)
        if primary:
            if recommendation != "alternative" or decision["alternative_part_id"] != part:
                raise action_error("STOCK_CHANGED","The requested substitute is not the eligible recommendation.")
            recommendation = decision["alternative_recommendation"]
        if recommendation != kind:
            raise action_error("STOCK_CHANGED","Current inventory supports a different action.")
        if kind == "stock_reservation":
            if work_id := payload.get("work_order_id"):
                order = tx.get("work_orders",work_id)
                if not order or order["plant_id"] != plant or (equipment and order["equipment_id"] != equipment):
                    raise missing()
                owner.require_visible(order,"requested_by")
                if order["status"] not in {"open","in_progress"}:
                    raise state_conflict()
            return payload, bool(primary)
        payload.update(demand_quantity=payload["quantity"],local_coverage=decision["local_coverage"],
                       remote_coverage=decision["remote_coverage"],stock_snapshot=snapshot)
        if kind == "stock_transfer":
            payload["lines"] = decision["lines"]
            payload["quantity"] = decision["remote_coverage"]
        else:
            if supplier_id := payload.get("supplier_id"):
                supplier = active(tx,"suppliers",supplier_id)
                if part not in supplier["supplied_part_ids"]:
                    raise action_error("VALIDATION_FAILED","The supplier does not carry this part.",422)
            payload["quantity"] = decision["shortfall"]
        return payload, True

    def validate_context(self, tx, uid, plant, session, version, now, equipment=None, *, input_id=None):
        if not session:
            if version not in {None,0}:
                raise action_error("STALE_CONTEXT","Standalone proposals use context version zero.")
            return 0
        row = tx.get("voice_sessions",session)
        if not row or row.get("owner_uid") != uid or row.get("plant_id") != plant:
            raise missing()
        if (row.get("status") != "active" or row["expires_at"] <= now
                or version != row.get("context_version")
                or (equipment is not None and row.get("equipment_id") != equipment)):
            raise action_error("STALE_CONTEXT","Refresh the action against the current equipment context.")
        if input_id and row.get('voice_input_id') != input_id:
            raise action_error('STALE_CONTEXT','The voice turn is no longer active.')
        if (row.get("input_pending") or row.get('voice_input_id')) and not input_id:
            raise action_error("CONTEXT_PENDING","Wait for the current conversation input to resolve.")
        return version

    def propose(self, actor, command, key, request_id, *, input_id=None, evidence=None):
        action_id = new_id("act")
        try:
            raw = INPUTS[command.kind].model_validate(command.payload).model_dump(exclude_none=True)
        except ValidationError as error:
            raise Problem(422,"VALIDATION_FAILED","The action payload is invalid.",[
                {"field":"payload."+".".join(map(str,item["loc"])), "issue":item["type"]} for item in error.errors()
            ]) from error

        def apply(tx, principal, now, audit):
            principal.require_plant(command.plant_id)
            audit.update(plant_id=command.plant_id,action_id=action_id)
            active(tx,"plants",command.plant_id)
            version = self.validate_context(tx,principal.uid,command.plant_id,command.session_id,
                                            command.context_version,now,raw.get("equipment_id"),input_id=input_id)
            if command.session_id and not raw.get("equipment_id"):
                raise Problem(422,"VALIDATION_FAILED","Conversation actions require an equipment ID.")
            if evidence is not None and input_id:
                drafts = tx.query('pending_actions', owner_uid=principal.uid, plant_id=command.plant_id,
                                  session_id=command.session_id, status='proposed')
                if any(draft['context_version'] == version and draft['expires_at'] > now for _, draft in drafts):
                    raise Problem(409, 'PENDING_ACTION_EXISTS', 'Review, cancel, or correct the current proposal before drafting another.')
            payload, approval = self.normalize(tx,command.kind,command.plant_id,principal,raw,now)
            row = {"owner_uid":principal.uid,"plant_id":command.plant_id,"kind":command.kind,
                   "payload":payload,"intent":raw,"payload_hash":digest({
                       "kind":command.kind,"plant_id":command.plant_id,"context_version":version,
                       "session_id":command.session_id,"payload":payload}),
                   "context_version":version,"approval_required":approval,"status":"proposed",
                   "expires_at":now+timedelta(minutes=10),"created_at":now,"updated_at":now,
                   "version":0,"schema_version":1,"data_origin":"synthetic"}
            if command.session_id:
                row["session_id"] = command.session_id
            if evidence is not None and input_id:
                timeline = [{ 'kind':kind,'occurred_at':now,'context_version':version,'turn_id':input_id}
                            for kind in ('action_prepared','confirmation_required')]
                row['workflow'] = {**evidence, 'prepared_at': now, 'timeline':evidence.get('timeline', []) + timeline}
            tx.create("pending_actions",action_id,row)
            return 201, action_view(action_id,row), "action_proposed"

        return self.mutate(actor,"propose",key,command.model_dump(),request_id,apply)

    def transition(self, actor, action_id, verb, command, key, request_id, *, draft_input_id=None):
        def apply(tx, principal, now, audit):
            row = tx.get("pending_actions",action_id)
            if not row or not principal.can_view(row,"owner_uid"):
                raise missing()
            audit.update(plant_id=row["plant_id"],action_id=action_id)
            if draft_input_id:
                if verb != 'cancel' or row['status'] != 'proposed':
                    raise state_conflict()
                self.validate_context(tx, principal.uid, row['plant_id'], row.get('session_id'),
                                      row['context_version'], now, input_id=draft_input_id)
            if verb == "review":
                principal.require_supervisor()
                if row["owner_uid"] == principal.uid:
                    raise Problem(403,"FORBIDDEN","Requesters cannot approve or reject their own requests.")
            elif row["owner_uid"] != principal.uid:
                raise Problem(403,"FORBIDDEN","Only the requester can perform this transition.")
            expected_states = {
                "confirm":{"proposed"}, "cancel":{"proposed","awaiting_approval"}, "review":{"awaiting_approval"},
            }
            if row["status"] == "expired":
                raise action_error("ACTION_EXPIRED","This action has expired.",410)
            if verb == "confirm" and row["status"] == "invalidated" and row.get("failure_code") == "STALE_CONTEXT":
                raise action_error("STALE_CONTEXT","Refresh the action against the current equipment context.")
            if row["status"] not in expected_states[verb]:
                raise state_conflict()
            if row["expires_at"] <= now:
                return self.invalidate(tx,action_id,row,now,"expired",action_error("ACTION_EXPIRED","This action has expired.",410))

            if verb == "cancel":
                if command.reason:
                    audit["details"]["reason_provided"] = True
                return self.change(tx,action_id,row,now,{"status":"cancelled"},"action_cancelled")
            if row["payload_hash"] != command.payload_hash:
                raise state_conflict()
            if verb == "review" and command.decision == "reject":
                return self.change(tx,action_id,row,now,
                    {"status":"rejected","reviewed_by":principal.uid,"reviewed_at":now,
                     "review_reason":command.reason},"approval_rejected")
            if verb == "confirm":
                if row["context_version"] != command.context_version:
                    raise action_error("STALE_CONTEXT","The confirmation refers to another context version.")
                try:
                    self.validate_context(tx,principal.uid,row["plant_id"],row.get("session_id"),
                                          row["context_version"],now,row["payload"].get("equipment_id"))
                except Problem as error:
                    if error.code not in {"STALE_CONTEXT","NOT_FOUND"}:
                        raise
                    stale = action_error("STALE_CONTEXT","Refresh the action against the current equipment context.")
                    return self.invalidate(tx,action_id,row,now,"invalidated",stale)
            owner = principal if row["owner_uid"] == principal.uid else load_actor(tx,row["owner_uid"])
            owner.require_plant(row["plant_id"])
            active(tx,"plants",row["plant_id"])
            try:
                if "intent" not in row:
                    raise action_error("STATE_CONFLICT","Create a fresh proposal from the current records.")
                payload, approval = self.normalize(tx,row["kind"],row["plant_id"],owner,row["intent"],now)
                if payload != row["payload"] or approval != row["approval_required"]:
                    raise action_error("STOCK_CHANGED","The action no longer matches the confirmed details.")
            except Problem as error:
                if error.status in {404,409,422}:
                    changed = action_error("STOCK_CHANGED","The action needs a fresh proposal based on current records.")
                    return self.invalidate(tx,action_id,row,now,"invalidated",changed)
                raise

            fields = {"confirmed_at":now} if verb == "confirm" else {
                "reviewed_by":principal.uid,"reviewed_at":now,"review_reason":command.reason,
            }
            if row.get('workflow'):
                audit['milestones'] = ['authorization_verified']
                if verb == 'confirm':
                    audit['milestones'].append('user_confirmation_received')
                    event = {'kind':'user_confirmation_received','occurred_at':now,'context_version':row['context_version']}
                    row['workflow'] = {**row['workflow'], 'timeline':row['workflow'].get('timeline', []) + [event]}
                    fields['workflow'] = row['workflow']
            if verb == "confirm" and approval:
                fields.update(status="awaiting_approval",expires_at=now+timedelta(hours=24))
                if 'milestones' in audit:
                    audit['milestones'].append('approval_required')
                return self.change(tx,action_id,row,now,fields,"confirmation_received",202)
            self.commit(tx,action_id,row,now,fields,audit)
            return self.change(tx,action_id,row,now,fields,"action_executed")

        return self.mutate(actor,f"{verb}:{action_id}",key,command.model_dump(),request_id,apply)

    def commit(self, tx, action_id, row, now, fields, audit):
        kind = row["kind"]
        collection, _, initial = TARGETS[kind]
        payload = row["payload"]
        record_id = "record-" + action_id
        record = {field:payload[field] for field in RECORD_FIELDS[kind] if field in payload}
        record.update(action_id=action_id,plant_id=row["plant_id"],requested_by=row["owner_uid"],
                      status=initial,created_at=now,updated_at=now,version=0,schema_version=1,data_origin=row["data_origin"])
        if kind == "stock_reservation":
            index = f"{payload['warehouse_id']}~{payload['part_id']}"
            stock = tx.get("inventory",index)
            held = stock["reserved"] + payload["quantity"]
            if held > stock["on_hand"]:
                raise action_error("STOCK_CHANGED","The requested quantity is no longer available.")
            tx.update("inventory",index,{"reserved":held,"available_quantity":stock["on_hand"]-held,
                                        "updated_at":now,"version":stock["version"]+1})
        tx.create(collection,record_id,record)
        fields.update(status="succeeded",record_id=record_id,receipt=receipt(action_id,record_id,kind,record))
        if row.get('workflow'):
            events = [{'kind':kind,'occurred_at':now,'context_version':row['context_version']}
                      for kind in ('action_executed','receipt_generated')]
            fields['workflow'] = {**row['workflow'], 'completed_at': now, 'timeline':row['workflow'].get('timeline', []) + events}
            audit['milestones'].append('receipt_generated')
        audit["record_id"] = record_id

    def change(self, tx, key, row, now, fields, event, status=200):
        values = {**fields,"updated_at":now,"version":row["version"]+1}
        tx.update("pending_actions",key,values)
        return status, action_view(key,{**row,**values}), event

    def invalidate(self, tx, key, row, now, status, error):
        tx.update("pending_actions",key,{"status":status,"failure_code":error.code,"updated_at":now,"version":row["version"]+1})
        return error.status, error, f"action_{status}"

    def mutate(self, actor, operation, key, request, request_id, apply):
        now = self.clock()
        audit_id = new_id("audit")
        replay_id = digest([actor.uid,operation,key])
        request_hash = digest(request)

        def perform(tx):
            principal = load_actor(tx,actor.uid)
            prior = tx.get("idempotency_keys",replay_id)
            if prior and prior["expires_at"] > now:
                if prior["request_hash"] != request_hash:
                    raise Problem(409,"IDEMPOTENCY_MISMATCH","This idempotency key was used with another payload.")
                prior_plant = prior.get("plant_id")
                if prior_plant:
                    principal.require_plant(prior_plant)
                if operation.startswith("review:"):
                    principal.require_supervisor()
                return prior["response_status"],prior["response_body"]
            audit = {"actor_uid":principal.uid,"actor_role":principal.role,"occurred_at":now,
                     "request_id":request_id,"details":{},"schema_version":1,"data_origin":"synthetic"}
            try:
                status, result, event = apply(tx,principal,now,audit)
                cache = True
            except Problem as problem:
                if problem.status >= 500:
                    raise
                status, result, event = problem.status, problem, "transition_rejected"
                cache = False
            if isinstance(result,Problem):
                audit["reason_code"] = result.code
                result = result.envelope(request_id)
            body = jsonable_encoder(result)
            milestones = audit.pop('milestones', [])
            audit.update(event_type=event,outcome="success" if status < 400 else "denied")
            tx.create("audit_logs",audit_id,audit)
            for milestone in milestones:
                tx.create('audit_logs', new_id('audit'), {**audit, 'event_type': milestone})
            if cache:
                replay = {"actor_uid":principal.uid,"operation":operation,"request_hash":request_hash,
                          "response_status":status,"response_body":body,"expires_at":now+timedelta(hours=24)}
                if "plant_id" in audit:
                    replay["plant_id"] = audit["plant_id"]
                if prior:
                    tx.update("idempotency_keys",replay_id,replay)
                else:
                    tx.create("idempotency_keys",replay_id,replay)
            return status, body

        return self.store.atomic(perform)
