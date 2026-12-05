"""Machine-readable inputs and expected results for later backend tests."""
from dataset_common import DATE, VERSION, emit_json, utc

# Fact names are evaluated by validate_dataset. Future outcomes remain design expectations.
ROWS = (
    ("A", "Sufficient local stock", {"equipment_id":"a-c-07","part_id":"sp-002","warehouse_id":"wh-a-01","quantity":2},
     {"available_local":8}, "propose_local_reservation"),
    ("B", "Remote warehouse stock", {"equipment_id":"a-c-07","part_id":"sp-001","warehouse_id":"wh-a-01","quantity":2},
     {"plant_totals":{"plant-a":0,"plant-b":4,"plant-c":2},"ranked_remote":["wh-b-01","wh-c-01"]}, "propose_transfer_wh_b_01_to_wh_a_01"),
    ("C", "No stock or replacement", {"equipment_id":"a-p-02","part_id":"sp-004","warehouse_id":"wh-a-01","quantity":1},
     {"available_global":0,"alternatives":[]}, "propose_procurement_then_confirm_and_review"),
    ("D", "Approved alternative", {"equipment_id":"a-c-08","part_id":"sp-005","warehouse_id":"wh-a-01","quantity":2},
     {"available_global":0,"alternatives":["sp-006"],"alternative_local":5}, "propose_alternative_and_require_approval"),
    ("E", "Partial stock with combined coverage", {"equipment_id":"a-c-07","part_id":"sp-003","warehouse_id":"wh-a-01","quantity":5},
     {"available_local":1,"available_global":5,"ranked_remote":["wh-b-01","wh-c-01"]}, "propose_multi_source_transfer_for_four"),
    ("F", "Fully reserved physical stock", {"equipment_id":"a-c-08","part_id":"sp-007","warehouse_id":"wh-a-01","quantity":1},
     {"available_local":0,"on_hand":3,"reserved":3}, "show_no_availability"),
    ("G", "Voice correction", {"equipment_id":"a-c-07","corrected_equipment_id":"a-c-08",
       "utterances":["C-07 mein alarm aa raha hai.","Ruko, C-07 nahi, C-08 hai."]},
     {"equipment_context_distinct":True}, "invalidate_previous_proposal_and_recompute"),
    ("H", "Unauthorized approval", {"actor_uid":"demo-a-01","action_id":"action-demo-awaiting"},
     {"actor_role":"technician","action_status":"awaiting_approval"}, "deny_approval"),
    ("I", "Cancelled action", {"actor_uid":"demo-a-01","equipment_id":"a-c-07","kind":"work_order","command":"cancel"},
     {"actor_role":"technician","equipment_exists":True}, "cancel_new_draft_without_creating_work_order"),
    ("J", "Duplicate confirmation", {"actor_uid":"demo-a-01","equipment_id":"a-c-07","retry_count":2,"key":"11111111-1111-4111-8111-111111111111"},
     {"actor_role":"technician","equipment_exists":True}, "create_only_one_business_record"),
    ("K", "Invalid equipment", {"equipment_id":"a-missing"}, {"equipment_exists":False}, "not_found"),
    ("L", "Missing knowledge", {"equipment_id":"c-ac-21","document_id":"doc-missing~r1"}, {"document_exists":False}, "report_missing_source"),
    ("M", "Concurrent reservation", {"equipment_id":"a-c-07","part_id":"sp-003","warehouse_id":"wh-a-01","quantity":1,"actors":["demo-a-01","demo-a-02"]},
     {"available_local":1,"actors_active":True}, "only_one_reservation_commits"),
    ("N", "Stale context", {"equipment_id":"a-c-07","corrected_equipment_id":"a-c-08","draft_revision":1,"current_revision":2},
     {"equipment_context_distinct":True}, "reject_stale_confirmation"),
    ("O", "Invalid quantity", {"equipment_id":"a-c-07","part_id":"sp-002","warehouse_id":"wh-a-01","quantity":0},
     {"equipment_exists":True}, "reject_nonpositive_quantity"),
    ("P", "Inactive employee", {"actor_uid":"demo-c-03"}, {"actor_active":False}, "deny_inactive_employee"),
    ("Q", "Conflicting sources", {"equipment_id":"a-c-07","ticket_ids":["t-1001","t-1002"]},
     {"conflicting_tickets":True}, "clarify_cause_or_escalate"),
    ("R", "Database unavailable", {"equipment_id":"a-c-07","inject_dependency_failure":"firestore"},
     {"equipment_exists":True}, "return_dependency_unavailable_without_claiming_stock"),
    ("S", "Supervisor queue", {"actor_uid":"demo-a-04","action_id":"action-demo-awaiting"},
     {"actor_role":"supervisor","action_status":"awaiting_approval"}, "show_restricted_action_in_queue_before_deadline"),
    ("T", "No matching nameplate", {"nameplate_serial":"BK-FICTIONAL-UNKNOWN","plant_id":"plant-a"},
     {"nameplate_matches":0}, "ask_user_to_identify_equipment"),
    ("U", "Critical escalation", {"equipment_id":"c-ac-21"}, {"criticality":"critical"}, "follow_authorized_escalation"),
    ("V", "Deterministic tie and partial shortfall", {"part_id":"sp-003","warehouse_id":"wh-a-01","quantity":8},
     {"available_global":5,"ranked_remote":["wh-b-01","wh-c-01"]}, "propose_procurement_for_three"),
    ("W", "Stale stock observation", {"part_id":"sp-050","warehouse_id":"wh-c-02"},
     {"observation_age_days":45}, "report_unknown_when_past_freshness_limit"),
)


def scenario_manifest():
    return {"schema_version": VERSION, "data_origin": "synthetic", "evaluate_at": utc(DATE), "scenarios": [
        {"id": code, "title": title, "inputs": inputs, "preconditions": facts, "future_outcome": result,
         "future_outcome_status": "NOT VERIFIED"} for code, title, inputs, facts, result in ROWS]}


def write_scenarios(root, overwrite=False):
    emit_json(root, "manifests/scenarios.json", scenario_manifest(), overwrite)
