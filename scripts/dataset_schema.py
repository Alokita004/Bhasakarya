"""JSON Schema contracts for synthetic Firestore seed documents."""
import re

from dataset_common import COUNTS, TIMESTAMPS, emit_json

FIELDS = {
    "plants": "code name organization active",
    "warehouses": "plant_id code name active",
    "equipment": "plant_id asset_code aliases type name description location manufacturer model serial_number nameplate criticality status maintenance_status last_maintenance_at next_maintenance_at assigned_technician_id part_ids knowledge_document_ids",
    "parts": "sku name unit active supplier_ids",
    "inventory": "warehouse_id plant_id part_id on_hand reserved available_quantity minimum_stock reorder_quantity observed_at source",
    "suppliers": "code name active supplied_part_ids lead_time_days",
    "supplier_parts": "supplier_id part_id active",
    "employees": "employee_code auth_uid display_name email role plant_ids preferred_language active",
    "equipment_parts": "equipment_id part_id purpose active",
    "compatible_parts": "equipment_id primary_part_id alternative_part_id status approved_by approved_at constraints",
    "knowledge_documents": "document_id revision title kind plant_ids allowed_roles equipment_ids part_ids storage_key checksum status locator_index department effective_date policy_document_ids",
    "maintenance_tickets": "plant_id equipment_id ticket_code fault_category reported_symptoms description summary reported_by assigned_technician_id priority status opened_at part_ids document_id related_document_ids resolution? resolved_at?",
    "pending_actions": "owner_uid plant_id kind payload payload_hash context_version approval_required expires_at status confirmed_at? reviewed_by? reviewed_at? review_reason? record_id? session_id? failure_code?",
    "work_orders": "code action_id plant_id equipment_id issue priority status requested_by source_ticket_id?",
    "transfer_requests": "code action_id plant_id destination_warehouse_id part_id quantity lines status requested_by",
    "procurement_requests": "code action_id plant_id warehouse_id part_id quantity reason supplier_id? status requested_by",
    "stock_reservations": "code action_id plant_id warehouse_id part_id quantity status requested_by work_order_id?",
    "audit_logs": "occurred_at actor_uid actor_role plant_id action_id record_id event_type outcome request_id details",
}
ENUMS = {
    "equipment": {"status": ("active", "out_of_service", "retired"), "criticality": ("standard", "critical"),
                  "maintenance_status": ("scheduled", "review_due")},
    "employees": {"role": ("technician", "supervisor", "administrator"), "preferred_language": ("hi-IN", "en-IN", "hinglish")},
    "compatible_parts": {"status": ("approved", "withdrawn")},
    "maintenance_tickets": {"status": ("open", "resolved", "closed")},
    "pending_actions": {
        "kind": ("work_order", "stock_reservation", "stock_transfer", "procurement"),
        "status": ("proposed", "awaiting_approval", "succeeded", "rejected", "cancelled", "expired", "invalidated", "failed", "executing"),
    },
    "work_orders": {"status": ("open", "in_progress", "completed", "cancelled")},
    "transfer_requests": {"status": ("requested", "in_transit", "completed", "cancelled")},
    "procurement_requests": {"status": ("requested", "ordered", "received", "cancelled")},
    "stock_reservations": {"status": ("active", "released", "consumed")},
    "knowledge_documents": {"status": ("published", "withdrawn"), "kind": ("manual", "sop", "policy", "ticket")},
}
STRING_LISTS = {"aliases", "allowed_roles"}
NONNEGATIVE = {"version", "context_version", "on_hand", "reserved", "available_quantity",
               "minimum_stock", "reorder_quantity", "lead_time_days"}
ID_PATTERN = r"^[a-z0-9][a-z0-9_-]*(~[a-z0-9][a-z0-9_-]*)*$"
CHANGEABLE = set(COUNTS) - {"audit_logs"}
STRING = {"type": "string", "minLength": 1}
KEY = {"type": "string", "pattern": ID_PATTERN}
POSITIVE = {"type": "integer", "minimum": 1}


def field_schema(collection, field):
    choices = ENUMS.get(collection, {}).get(field)
    if choices:
        return {"enum": list(choices)}
    if field in TIMESTAMPS:
        return {"type": "string", "format": "date-time", "pattern": r"Z$"}
    if field in {"active", "approval_required"}:
        return {"type": "boolean"}
    if field == "schema_version":
        return {"const": 1}
    if field == "data_origin":
        return {"const": "synthetic"}
    if field == "priority":
        return {"enum": ["routine", "high", "critical"]}
    if field in NONNEGATIVE:
        return {"type": "integer", "minimum": 0}
    if field == "quantity":
        return POSITIVE
    if field.endswith("_ids") or field in STRING_LISTS:
        return {"type": "array", "items": KEY if field.endswith("_ids") else STRING, "uniqueItems": True}
    if field.endswith("_id") or field in {"auth_uid", "actor_uid", "owner_uid", "requested_by", "reported_by",
                                         "reviewed_by", "approved_by"}:
        return KEY
    if field in {"checksum", "payload_hash"}:
        return {"type": "string", "pattern": "^[a-f0-9]{64}$"}
    if field == "email":
        return {"type": "string", "format": "email", "pattern": r"^[a-z0-9-]+@bhashakarya\.example$"}
    if field == "effective_date":
        return {"type": "string", "format": "date"}
    if field == "nameplate":
        return object_schema({key: STRING for key in ("asset_code", "model", "serial_number", "plant_code")})
    if field == "lines":
        return {"type": "array", "minItems": 1, "items": object_schema({
            "source_warehouse_id": KEY, "quantity": POSITIVE})}
    if field == "locator_index":
        return {"type": "array", "minItems": 1, "items": object_schema({"section": STRING, "page?": POSITIVE})}
    if field == "details":
        return object_schema({"kind": STRING, "mode": {"const": "historical_fixture"}})
    if field == "payload":
        return {"type": "object", "minProperties": 1}
    return STRING


def object_schema(fields):
    return {"type": "object", "required": [key for key in fields if not key.endswith("?")],
            "properties": {key.rstrip("?"): value for key, value in fields.items()},
            "additionalProperties": False}


def schema_definitions():
    definitions = {}
    for collection, names in FIELDS.items():
        base = "data_origin schema_version created_at updated_at version" if collection in CHANGEABLE else "data_origin schema_version"
        fields = {key: field_schema(collection, key.rstrip("?")) for key in (base + " " + names).split()}
        definitions[collection] = object_schema(fields)
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "$defs": definitions}


def write_schema(root, overwrite=False):
    emit_json(root, "schemas/firestore-records.schema.json", schema_definitions(), overwrite)


def verify_key(key):
    return isinstance(key, str) and re.fullmatch(ID_PATTERN, key) is not None
