"""Scoped operational reads and results."""
import base64
import hashlib
import hmac
import json
import secrets
from collections import Counter
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Query
from fastapi.responses import PlainTextResponse

from ..dependencies import ActorDep, ServicesDep
from ..errors import Problem, missing
from ..models.contracts import (Action, AuditEvent, ContextProfile, Dashboard, Equipment, Id, Page, Profile, Record, SearchInput,
                               SearchResult, StockDecision, StockInput, StockRow, Ticket, Catalog, DocumentSummary)
from ..services.actions import TARGETS, action_view, record_view

router = APIRouter()
LIMIT = Annotated[int, Query(ge=1, le=100)]
CURSOR = Annotated[str | None, Query(max_length=800)]
CURSOR_KEY = secrets.token_bytes(32)


def page(rows, cursor, limit, scope):
    scope = json.dumps(scope,sort_keys=True,separators=(",",":")).encode()
    if cursor:
        try:
            signature, encoded = cursor.split(".",1)
            expected = hmac.new(CURSOR_KEY,scope+encoded.encode(),hashlib.sha256).hexdigest()
            if not hmac.compare_digest(signature,expected):
                raise ValueError
            marker = base64.urlsafe_b64decode(encoded).decode()
            rows = rows[next(index for index,item in enumerate(rows) if item[0] == marker)+1:]
        except (UnicodeError,ValueError,StopIteration) as error:
            raise Problem(400,"INVALID_REQUEST","The cursor is invalid for this query.") from error
    result = {"items":[row for _,row in rows[:limit]]}
    if len(rows) > limit:
        encoded = base64.urlsafe_b64encode(rows[limit-1][0].encode()).decode()
        result["next_cursor"] = hmac.new(CURSOR_KEY,scope+encoded.encode(),hashlib.sha256).hexdigest()+"."+encoded
    return result


def scoped_get(store, collection, key, actor):
    row = store.get(collection,key)
    if not row or row["plant_id"] not in actor.plant_ids:
        raise missing()
    return row


@router.get("/auth/me",response_model=Profile)
def profile(actor: ActorDep, services: ServicesDep):
    return {"uid":actor.uid,"display_name":actor.display_name,"role":actor.role,
            "plant_ids":actor.plant_ids,"mode":services.settings.mode}


@router.get("/equipment",response_model=Page[Equipment],response_model_exclude_none=True)
def equipment_list(actor: ActorDep, services: ServicesDep, plant_id: Id, asset_code: str | None = None,
                   q: Annotated[str | None,Query(max_length=120)] = None,
                   limit: LIMIT = 20, cursor: CURSOR = None):
    actor.require_plant(plant_id)
    rows = []
    for key,row in sorted(services.store.query("equipment",plant_id=plant_id)):
        names = [row["asset_code"],*row.get("aliases",[])]
        if asset_code and asset_code.casefold() not in {name.casefold() for name in names}:
            continue
        if q and q.casefold() not in " ".join([*names,row["type"],row["description"]]).casefold():
            continue
        rows.append((key,{"id":key,**row}))
    return page(rows,cursor,limit,["equipment",actor.uid,plant_id,asset_code,q])


@router.get("/equipment/{equipment_id}",response_model=Equipment)
def equipment_detail(equipment_id: Id, actor: ActorDep, services: ServicesDep):
    return {"id":equipment_id,**scoped_get(services.store,"equipment",equipment_id,actor)}


@router.get("/equipment/{equipment_id}/history",response_model=Page[Ticket],response_model_exclude_none=True)
def history(equipment_id: Id, actor: ActorDep, services: ServicesDep, limit: LIMIT = 20, cursor: CURSOR = None):
    equipment = scoped_get(services.store,"equipment",equipment_id,actor)
    rows = services.store.query("maintenance_tickets",plant_id=equipment["plant_id"],equipment_id=equipment_id)
    values = [(key,{"ticket_id":key,**row}) for key,row in sorted(rows,key=lambda item:(item[1]["opened_at"],item[0]),reverse=True)]
    return page(values,cursor,limit,["history",actor.uid,equipment_id])


@router.get("/inventory",response_model=Page[StockRow],response_model_exclude_none=True)
def stock(actor: ActorDep, services: ServicesDep, plant_id: Id, part_id: Id, warehouse_id: Id | None = None,
          limit: LIMIT = 20, cursor: CURSOR = None):
    actor.require_plant(plant_id)
    rows = services.inventory.rows(services.store,plant_id,part_id,services.clock())
    if warehouse_id and warehouse_id not in rows:
        raise missing()
    selected = sorted((key,row) for key,row in rows.items() if warehouse_id in (None,key))
    return page(selected,cursor,limit,["inventory",actor.uid,plant_id,part_id,warehouse_id])


@router.post("/inventory/decisions",response_model=StockDecision,response_model_exclude_none=True)
def stock_decision(command: StockInput, actor: ActorDep, services: ServicesDep):
    actor.require_plant(command.plant_id)
    result,_ = services.inventory.decide(services.store,command.plant_id,command.warehouse_id,command.part_id,
                                         command.quantity,command.equipment_id,services.clock())
    return result


@router.post("/knowledge/search",response_model=SearchResult,response_model_exclude_none=True)
def search(command: SearchInput, actor: ActorDep, services: ServicesDep):
    return {"citations":services.knowledge.search(actor,command)}


@router.get("/catalog",response_model=Catalog)
def catalog(plant_id: Id, actor: ActorDep, services: ServicesDep):
    actor.require_plant(plant_id)
    return services.inventory.catalog(services.store, plant_id)


@router.get("/knowledge/documents",response_model=Page[DocumentSummary],response_model_exclude_none=True)
def document_list(plant_id: Id, actor: ActorDep, services: ServicesDep,
                  limit: LIMIT = 20, cursor: CURSOR = None):
    actor.require_plant(plant_id)
    rows = []
    for key,row in sorted(services.store.query("knowledge_documents",status="published")):
        if services.knowledge.allowed(row,actor,plant_id):
            item = {field:row[field] for field in ("document_id","revision","title","kind","data_origin")}
            item["url"] = f"/api/v1/knowledge/documents/{row['document_id']}/revisions/{row['revision']}"
            rows.append((key,item))
    return page(rows,cursor,limit,["knowledge",actor.uid,actor.role,plant_id])


@router.get("/knowledge/documents/{document_id}/revisions/{revision}",response_class=PlainTextResponse)
def source(document_id: Id, revision: Id, actor: ActorDep, services: ServicesDep):
    content = services.knowledge.open(actor,document_id,revision)
    return PlainTextResponse(content,headers={"X-Content-Type-Options":"nosniff","Cache-Control":"private, no-store"})


def resource_routes(kind, collection, path):
    def listing(actor: ActorDep, services: ServicesDep, plant_id: Id,
                status: Annotated[str | None,Query(max_length=32)] = None, limit: LIMIT = 20, cursor: CURSOR = None):
        actor.require_plant(plant_id)
        filters = {"plant_id":plant_id}
        if actor.role == "technician":
            filters["requested_by"] = actor.uid
        if status:
            filters["status"] = status
        rows = services.store.query(collection,**filters)
        rows.sort(key=lambda item:(item[1]["created_at"],item[0]),reverse=True)
        values = [(key,record_view(key,row,kind)) for key,row in rows]
        return page(values,cursor,limit,[collection,actor.uid,actor.role,plant_id,status])

    def detail(record_id: Id, actor: ActorDep, services: ServicesDep):
        row = scoped_get(services.store,collection,record_id,actor)
        actor.require_visible(row,"requested_by")
        return record_view(record_id,row,kind)

    router.add_api_route("/"+path,listing,methods=["GET"],response_model=Page[Record],
                         response_model_exclude_none=True,name=f"List {path}")
    router.add_api_route("/"+path+"/{record_id}",detail,methods=["GET"],response_model=Record,name=f"Read {path}")


for kind,(collection,route,_) in TARGETS.items():
    resource_routes(kind,collection,route)


@router.get("/actions/{action_id}",response_model=Action,response_model_exclude_none=True)
def action_detail(action_id: Id, actor: ActorDep, services: ServicesDep):
    row = scoped_get(services.store,"pending_actions",action_id,actor)
    actor.require_visible(row,"owner_uid")
    return action_view(action_id,row,services.store,services.clock())


@router.get('/contexts/{session_id}/voice-actions', response_model=Page[Action], response_model_exclude_none=True)
def voice_actions(session_id: Id, context_version: int, actor: ActorDep, services: ServicesDep):
    principal, context = services.contexts.current(actor, session_id, context_version, allow_expired_input=True)
    rows = services.store.query('pending_actions', session_id=session_id, owner_uid=principal.uid,
                                plant_id=context['plant_id'])
    ordered = sorted(((key, row) for key, row in rows if row.get('workflow')),
                     key=lambda item: (item[1]['updated_at'], item[0]), reverse=True)
    return {'items': [action_view(key, row, services.store, services.clock()) for key, row in ordered[:10]]}


@router.get('/contexts/{session_id}', response_model=ContextProfile)
def current_context(session_id: Id, actor: ActorDep, services: ServicesDep):
    row = scoped_get(services.store, 'voice_sessions', session_id, actor)
    if row['owner_uid'] != actor.uid or row['status'] != 'active' or row['expires_at'] <= services.clock():
        raise missing()
    return {'session_id':session_id, 'equipment_id':row['equipment_id'], 'context_version':row['context_version']}


def pending(services, plant_id, now):
    rows = services.store.query("pending_actions",plant_id=plant_id,status="awaiting_approval")
    return [(key,row) for key,row in rows if row["expires_at"] > now]


@router.get("/approvals",response_model=Page[Action],response_model_exclude_none=True)
def approvals(actor: ActorDep, services: ServicesDep, plant_id: Id, limit: LIMIT = 20, cursor: CURSOR = None):
    actor.require_supervisor()
    actor.require_plant(plant_id)
    rows = [(key,action_view(key,row)) for key,row in sorted(pending(services,plant_id,services.clock()))
            if row["owner_uid"] != actor.uid]
    return page(rows,cursor,limit,["approvals",actor.uid,plant_id])


@router.get("/dashboard",response_model=Dashboard,response_model_exclude_none=True)
def dashboard(actor: ActorDep, services: ServicesDep, plant_id: Id):
    actor.require_plant(plant_id)
    now = services.clock()
    work_orders = services.store.query("work_orders",plant_id=plant_id)
    actions = services.store.query("pending_actions",plant_id=plant_id)
    actions = [(key,row) for key,row in actions if actor.can_view(row,"owner_uid")]
    actions.sort(key=lambda item:(item[1]["created_at"],item[0]),reverse=True)
    stock = Counter()
    for _,row in services.store.query("inventory",plant_id=plant_id):
        quantity = services.inventory.available(row,now)
        stock["unknown" if quantity is None else "out" if quantity == 0 else "available"] += 1
    result = {"plant_id":plant_id,"work_order_counts":Counter(row["status"] for _,row in work_orders if actor.can_view(row,"requested_by")),
              "equipment_count":len(services.store.query("equipment",plant_id=plant_id)),
              "active_fault_count":len(services.store.query("maintenance_tickets",plant_id=plant_id,status="open")),
              "inventory_counts":stock,
              "recent_actions":[action_view(key,row,services.store,now) for key,row in actions[:10]]}
    if actor.role == "supervisor":
        result["pending_approval_count"] = sum(row["owner_uid"] != actor.uid for _,row in pending(services,plant_id,now))
    measured = [(key, row) for key, row in actions if row['status'] == 'succeeded' and row.get('receipt')
                and row.get('workflow', {}).get('completed_at') and row['workflow']['completed_at'].date() == now.date()]
    if measured:
        key, row = max(measured, key=lambda item: (bool(item[1]['workflow'].get('correction')), item[1]['workflow']['completed_at']))
        facts = row['workflow']
        result['wow'] = {**facts, 'action_id': key, 'receipt': row['receipt'],
                         'duration_ms': max(0, round((facts['completed_at']-facts['started_at']).total_seconds()*1000))}
    return result


@router.get("/audit",response_model=Page[AuditEvent],response_model_exclude_none=True)
def audit(actor: ActorDep, services: ServicesDep, plant_id: Id, action_id: Id | None = None,
          event_type: Annotated[str | None,Query(max_length=64)] = None,
          since: Annotated[datetime | None,Query(alias="from")] = None,
          until: Annotated[datetime | None,Query(alias="to")] = None, limit: LIMIT = 20, cursor: CURSOR = None):
    if actor.role not in {"supervisor","administrator"}:
        raise Problem(403,"FORBIDDEN","Audit access requires a supervisor or administrator.")
    if any(value is not None and value.utcoffset() is None for value in (since,until)) or (since and until and since > until):
        raise Problem(422,"VALIDATION_FAILED","Provide a valid timezone-aware audit range.")
    return audit_page(actor,services,plant_id,action_id,event_type,since,until,limit,cursor,"audit")


@router.get("/activity",response_model=Page[AuditEvent],response_model_exclude_none=True)
def activity(actor: ActorDep, services: ServicesDep, plant_id: Id, action_id: Id | None = None,
             limit: LIMIT = 20, cursor: CURSOR = None):
    return audit_page(actor,services,plant_id,action_id,None,None,None,limit,cursor,"activity")


def audit_page(actor,services,plant,action_id,event_type,since,until,limit,cursor,kind):
    actor.require_plant(plant)
    filters = {"plant_id":plant}
    if action_id:
        filters["action_id"] = action_id
        if kind == "activity":
            row = scoped_get(services.store,"pending_actions",action_id,actor)
            actor.require_visible(row,"owner_uid")
    if kind == "activity" and actor.role == "technician" and not action_id:
        filters["actor_uid"] = actor.uid
    if event_type:
        filters["event_type"] = event_type
    rows = [(key,row) for key,row in services.store.query("audit_logs",**filters)
            if (since is None or row["occurred_at"] >= since) and (until is None or row["occurred_at"] <= until)]
    rows.sort(key=lambda item:(item[1]["occurred_at"],item[0]),reverse=True)
    return page([(key,{"event_id":key,**row}) for key,row in rows],cursor,limit,
                [kind,actor.uid,actor.role,plant,action_id,event_type,str(since),str(until)])
