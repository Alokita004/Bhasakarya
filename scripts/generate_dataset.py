"""Build reproducible synthetic enterprise records."""
import csv
import io
import random
from datetime import timedelta

from dataset_common import COUNTS, DATE, SEED, VERSION, canonical, checksum, emit, emit_json, envelope, parser, run, utc
from generate_knowledge_documents import build_knowledge

CATEGORIES = (
    ("C-07", "Belt Conveyor", "belt-conveyor", "a", (1, 2, 3)),
    ("C-08", "Roller Conveyor", "roller-conveyor", "a", (5, 6, 7)),
    ("P-02", "Hydraulic Pump", "hydraulic-pump", "a", (4, 12, 13)),
    ("M-01", "Electric Motor", "electric-motor", "a", (8, 9, 10)),
    ("B-01", "Bearing Assembly", "bearing-assembly", "a", (14, 15, 16)),
    ("G-01", "Gearbox", "gearbox", "a", (17, 18, 19)),
    ("AC-01", "Air Compressor", "air-compressor", "a", (20, 21, 22)),
    ("C-11", "Belt Conveyor", "belt-conveyor", "b", (1, 2, 23)),
    ("C-12", "Roller Conveyor", "roller-conveyor", "b", (5, 6, 24)),
    ("P-11", "Centrifugal Pump", "centrifugal-pump", "b", (25, 26, 27)),
    ("M-11", "Electric Motor", "electric-motor", "b", (8, 28, 29)),
    ("B-11", "Bearing Assembly", "bearing-assembly", "b", (14, 30, 31)),
    ("CS-11", "Cooling System", "cooling-system", "b", (32, 33, 34)),
    ("TM-11", "Temperature Monitor", "temperature-monitor", "b", (1, 35, 36)),
    ("C-21", "Belt Conveyor", "belt-conveyor", "c", (1, 37, 38)),
    ("P-21", "Centrifugal Pump", "centrifugal-pump", "c", (25, 39, 40)),
    ("M-21", "Electric Motor", "electric-motor", "c", (8, 41, 42)),
    ("G-21", "Gearbox", "gearbox", "c", (17, 43, 44)),
    ("AC-21", "Air Compressor", "air-compressor", "c", (20, 45, 46)),
    ("CS-21", "Cooling System", "cooling-system", "c", (32, 47, 48)),
)
PART_LABELS = (
    "Temperature Sensor", "Conveyor Belt", "Idler Assembly", "Hydraulic Filter",
    "Roller Guide", "Approved Roller Guide B", "Roller Coupling", "Motor Terminal Cover",
    "Motor Fan Guard", "Motor Cooling Fan", "Terminal Gasket", "Hydraulic Seal Set",
    "Hydraulic Strainer", "Bearing Cartridge", "Bearing Cap", "Retainer Ring",
    "Gearbox Seal", "Gearbox Breather", "Inspection Port Cover", "Compressor Intake Filter",
    "Compressor Service Gasket", "Drain Assembly", "Conveyor Tension Indicator",
    "Roller End Cap", "Pump Seal Cartridge", "Pump Coupling Guard", "Pump Sight Glass",
    "Motor Mount Bracket", "Motor Encoder Cover", "Bearing Housing Shim", "Locking Collar",
    "Coolant Flow Indicator", "Coolant Filter", "Coolant Hose Kit", "Display Panel",
    "Sensor Bracket", "Belt Edge Guide", "Belt Scraper", "Pump Housing Gasket", "Suction Screen",
    "Motor Encoder", "Motor Vibration Probe", "Gearbox Sight Glass", "Gearbox Cover Gasket",
    "Compressor Separator", "Compressor Panel Seal", "Coolant Reservoir Cap",
    "Coolant Level Switch", "Conduit Gland", "Universal Mounting Bracket",
)
SIGNALS = {
    "belt-conveyor": ("over_temperature", "Over-temperature alarm after sustained conveying", "Operator held the job and forwarded the alarm history."),
    "roller-conveyor": ("tracking_noise", "Intermittent clatter near the roller guide", "The shift lead flagged the guide for a scoped inspection."),
    "hydraulic-pump": ("filter_alert", "Filter service indicator persisted after the next shift began", "The technician documented the alert and submitted a filter request."),
    "electric-motor": ("motor_noise", "New motor housing hum reported during normal production", "Maintenance logged the duty cycle and scheduled a review."),
    "bearing-assembly": ("vibration", "Unusual bearing vibration reported at a handover", "The technician attached the prior vibration report for follow-up."),
    "gearbox": ("gearbox_noise", "Gearbox noise changed during routine operation", "The technician added the noise observation to the repair history."),
    "air-compressor": ("air_supply", "Intermittent compressor service indication", "The lead captured service history for the next planned inspection."),
    "centrifugal-pump": ("flow_variation", "Flow variation reported by the line operator", "The assignee reviewed related records and documented the observations."),
    "cooling-system": ("cooling_alarm", "Cooling status indication repeated on the operator display", "The assignee reviewed the alert time and recorded a follow-up."),
    "temperature-monitor": ("reading_gap", "Brief gaps in the temperature monitor trend", "The assignee noted the missing windows for authorized review."),
}
SHIFTS = ("start-up handover", "mid-shift observation", "post-changeover review", "routine walk-through", "end-of-shift handover")
TICKET_STATES = ("closed", "resolved", "closed", "resolved", "open")


def part_key(number):
    return f"sp-{number:03d}"


def employee_key(plant, slot):
    return f"demo-{plant}-{slot:02d}"


def base(at=DATE, *, updated=None):
    return {"data_origin": "synthetic", "schema_version": VERSION, "version": 0,
            "created_at": utc(at), "updated_at": utc(updated or at)}


def catalog(records, rng):
    for index, letter in enumerate("abc"):
        plant = f"plant-{letter}"
        records["plants"][plant] = dict(base(), code=plant.upper(), name=f"Plant {letter.upper()}",
                                        organization="Bhasha Manufacturing Pvt. Ltd.", active=True)
        for slot in range(1, 3):
            warehouse = f"wh-{letter}-{slot:02d}"
            records["warehouses"][warehouse] = dict(base(), plant_id=plant, code=warehouse.upper(),
                                                       name=f"Plant {letter.upper()} stores {slot}", active=True)
        for slot, role in enumerate(("technician", "technician", "technician", "supervisor", "administrator"), 1):
            uid = employee_key(letter, slot)
            number = 5 * index + slot
            records["employees"][uid] = dict(
                base(), employee_code=f"EMP-{number:03d}", auth_uid=uid,
                display_name=f"Demo {role.title()} {letter.upper()}{slot}",
                email=f"emp-{number:03d}@bhashakarya.example", role=role,
                plant_ids=[plant], preferred_language=("hinglish", "hi-IN", "en-IN")[(slot-1) % 3],
                active=uid != "demo-c-03",
            )

    for index in range(1, 11):
        supplier = f"sup-{index:03d}"
        records["suppliers"][supplier] = dict(base(), code=supplier.upper(),
            name=f"Fictional Industrial Supply {index:02d}", active=True, supplied_part_ids=[],
            lead_time_days=rng.randint(3, 16))

    for number, name in enumerate(PART_LABELS, 1):
        key = part_key(number)
        suppliers = [f"sup-{(number + offset - 1) % 10 + 1:03d}" for offset in (0, 3)]
        records["parts"][key] = dict(base(), sku=key.upper(), name=name, unit="each",
                                       active=True, supplier_ids=suppliers)
        for supplier in suppliers:
            records["suppliers"][supplier]["supplied_part_ids"].append(key)
            records["supplier_parts"][f"{supplier}~{key}"] = dict(base(), supplier_id=supplier, part_id=key, active=True)

    for index, (code, name, category, letter, numbers) in enumerate(CATEGORIES, 1):
        key = f"{letter}-{code.lower()}"
        serial = f"BK-FICTIONAL-{index:04d}"
        model = f"BM-{category[:3].upper()}-{index:02d}"
        records["equipment"][key] = dict(
            base(), plant_id=f"plant-{letter}", asset_code=code, aliases=[code.replace("-", "")],
            type=category, name=name, description=f"{name} assigned to Plant {letter.upper()}, bay {index:02d}.",
            location=f"Bay {index:02d}", manufacturer="Bhasha Demo Equipment Works", model=model, serial_number=serial,
            nameplate={"asset_code": code, "model": model, "serial_number": serial, "plant_code": f"PLANT-{letter.upper()}"},
            criticality="critical" if code == "AC-21" else "standard",
            status="out_of_service" if code == "TM-11" else "active",
            maintenance_status="review_due" if index % 4 == 0 else "scheduled",
            last_maintenance_at=utc(DATE - timedelta(days=index + 12)),
            next_maintenance_at=utc(DATE + timedelta(days=35 - index)),
            assigned_technician_id=employee_key(letter, 1 + index % 2),
            part_ids=[part_key(n) for n in numbers], knowledge_document_ids=[])
        for number in numbers:
            part = part_key(number)
            records["equipment_parts"][f"{key}~{part}"] = dict(base(), equipment_id=key,
                part_id=part, purpose="catalogued maintenance spare", active=True)

    eligible = [k for k in records["equipment"] if k not in {"a-c-07", "a-p-02"}][:15]
    for key in eligible:
        primary, alternative, _ = records["equipment"][key]["part_ids"]
        approver = employee_key(key[0], 4)
        records["compatible_parts"][f"{key}~{primary}~{alternative}"] = dict(
            base(), equipment_id=key, primary_part_id=primary, alternative_part_id=alternative,
            status="approved", approved_by=approver, approved_at=utc(DATE),
            constraints="Synthetic fit approval for this asset only. Supervisor review required.",
        )


def stock(records, rng):
    fixtures = {
        "sp-001": (0, 0, 4, 0, 2, 0),
        "sp-002": (8, 3, 2, 0, 0, 0),
        "sp-003": (1, 0, 2, 0, 2, 0),
        "sp-004": (0, 0, 0, 0, 0, 0),
        "sp-005": (0, 0, 0, 0, 0, 0),
        "sp-006": (5, 0, 0, 0, 0, 0),
        "sp-007": (0, 0, 0, 0, 0, 0),
    }
    held = {("wh-a-01", "sp-007"): 3, ("wh-b-01", "sp-013"): 2}
    for index, (warehouse, site) in enumerate(records["warehouses"].items()):
        for part in records["parts"]:
            available = fixtures[part][index] if part in fixtures else rng.randint(0, 35)
            reserved = held.get((warehouse, part), 0)
            observed = DATE - timedelta(days=45) if (warehouse, part) == ("wh-c-02", "sp-050") else DATE
            records["inventory"][f"{warehouse}~{part}"] = dict(
                base(observed), warehouse_id=warehouse, plant_id=site["plant_id"],
                part_id=part, on_hand=available + reserved, reserved=reserved,
                available_quantity=available, minimum_stock=2, reorder_quantity=8,
                source="synthetic_fixture", observed_at=utc(observed))


def ticket_history(records):
    ordered = sorted(records["equipment"].items(), key=lambda item: (item[0] != "a-c-07", item[0]))
    for index, (equipment, asset) in enumerate(ordered):
        fault, symptoms, summary = SIGNALS[asset["type"]]
        for count, status in enumerate(TICKET_STATES):
            number = 1001 + 5 * index + count
            key = f"t-{number}"
            opened = DATE - timedelta(days=215 - 31 * count - index, hours=index % 8)
            closed = opened + timedelta(days=1 + index % 3, hours=count)
            description = f"{asset['asset_code']} at {asset['location']}. {symptoms}. Reported during {SHIFTS[count]}."
            if equipment == "a-c-07" and count == 0:
                description += " An initial shift note attributed the alarm to actual thermal buildup near the conveyor drive."
            if equipment == "a-c-07" and count == 1:
                description += " A later note attributed the earlier alarm to a sensor reporting fault. Cause remained unconfirmed."
            row = dict(base(opened, updated=None if status == "open" else closed),
                       plant_id=asset["plant_id"], equipment_id=equipment, ticket_code=key.upper(),
                       fault_category=fault, reported_symptoms=symptoms, description=description,
                       summary=description, reported_by=employee_key(equipment[0], 1),
                       assigned_technician_id=asset["assigned_technician_id"], priority="high" if count == 1 else "routine",
                       status=status, opened_at=utc(opened), part_ids=[asset["part_ids"][count % 3]],
                       document_id=f"doc-{number}~r1", related_document_ids=[])
            if status != "open":
                row.update(resolution=summary, resolved_at=utc(closed))
            records["maintenance_tickets"][key] = row


def business_history(records):
    def add(collection, key, kind, owner, plant, at, payload, state, needs_approval=False):
        action_id = f"action-{key}"
        confirmed = at + timedelta(minutes=6)
        acted = confirmed + timedelta(minutes=9) if needs_approval else confirmed
        row = dict(base(at, updated=acted), owner_uid=owner, plant_id=plant, kind=kind,
                   payload=payload, payload_hash=checksum(canonical({
                       "kind": kind, "plant_id": plant, "context_version": 0, "payload": payload,
                   })), context_version=0, approval_required=needs_approval,
                   expires_at=utc(confirmed + (timedelta(hours=24) if needs_approval else timedelta(minutes=4))),
                   status="succeeded", confirmed_at=utc(confirmed), record_id=key)
        if needs_approval:
            row.update(reviewed_by=employee_key(plant[-1], 4), reviewed_at=utc(acted),
                       review_reason="Authorized synthetic historical request")
        records["pending_actions"][action_id] = row
        records[collection][key] = dict(base(acted), code=key.upper(), action_id=action_id, plant_id=plant,
                                       requested_by=owner, status=state, **payload)
        if len(records["audit_logs"]) < 50:
            index = len(records["audit_logs"]) + 1
            actor = row.get("reviewed_by", owner)
            records["audit_logs"][f"audit-{index:04d}"] = dict(
                occurred_at=utc(acted), actor_uid=actor, actor_role=records["employees"][actor]["role"],
                plant_id=plant, action_id=action_id, record_id=key, event_type="action_executed",
                outcome="success", request_id=f"demo-history-{index:04d}",
                details={"kind": kind, "mode": "historical_fixture"}, data_origin="synthetic", schema_version=VERSION)

    for index, (ticket_id, ticket) in enumerate(list(records["maintenance_tickets"].items())[::3][:30]):
        at = DATE - timedelta(days=30 - index // 2, hours=index)
        add("work_orders", f"wo-{1001+index}", "work_order", ticket["assigned_technician_id"],
            ticket["plant_id"], at, {"equipment_id": ticket["equipment_id"], "issue": ticket["summary"],
            "priority": ticket["priority"], "source_ticket_id": ticket_id},
            ("open", "in_progress", "completed", "cancelled")[index % 4])
    for index in range(10):
        letter = "abc"[index % 3]
        source = "abc"[(index + 1) % 3]
        plant = f"plant-{letter}"
        part = part_key(11 + index)
        at = DATE - timedelta(days=44 - index)
        destination = f"wh-{letter}-01"
        add("transfer_requests", f"tr-{1001+index}", "stock_transfer", employee_key(letter, 1), plant, at,
            {"destination_warehouse_id": destination, "part_id": part, "quantity": 2,
             "lines": [{"source_warehouse_id": f"wh-{source}-01", "quantity": 2}]},
            ("requested", "in_transit", "completed", "cancelled")[index % 4], True)
        add("procurement_requests", f"pr-{1001+index}", "procurement", employee_key(letter, 2), plant, at,
            {"warehouse_id": destination, "part_id": part, "quantity": 3, "reason": "Historical replenishment review",
             "supplier_id": records["parts"][part]["supplier_ids"][0]},
            ("requested", "ordered", "received", "cancelled")[index % 4], True)
    for index, (warehouse, part, quantity, state) in enumerate((
        ("wh-a-01", "sp-007", 3, "active"), ("wh-b-01", "sp-013", 2, "active"),
        ("wh-a-02", "sp-016", 2, "released"), ("wh-c-01", "sp-021", 1, "consumed"),
    )):
        letter = warehouse[3]
        add("stock_reservations", f"sr-{1001+index}", "stock_reservation", employee_key(letter, 1),
            f"plant-{letter}", DATE - timedelta(days=3), {"warehouse_id": warehouse, "part_id": part, "quantity": quantity}, state)
    draft = {"warehouse_id": "wh-a-01", "part_id": "sp-004", "quantity": 1, "reason": "Filter demand"}
    records["pending_actions"]["action-demo-awaiting"] = dict(
        base(), kind="procurement", owner_uid="demo-a-01", plant_id="plant-a", payload=draft,
        payload_hash=checksum(canonical({"kind": "procurement", "plant_id": "plant-a", "context_version": 0, "payload": draft})),
        context_version=0, approval_required=True, expires_at=utc(DATE+timedelta(hours=24)), status="awaiting_approval",
        confirmed_at=utc(DATE))


def build_dataset():
    records = {name: {} for name in COUNTS}
    rng = random.Random(SEED)
    catalog(records, rng)
    stock(records, rng)
    ticket_history(records)
    business_history(records)
    knowledge_content = build_knowledge(records)
    return records, knowledge_content


def write_dataset(root, records, overwrite=False):
    for name, rows in records.items():
        emit_json(root, f"firestore/{name}.json", envelope(name, rows), overwrite)
    tickets = [{"id": key, **row} for key, row in sorted(records["maintenance_tickets"].items())]
    emit_json(root, "historical/maintenance_tickets.json", tickets, overwrite)
    rows = io.StringIO(newline="")
    fields = list(dict.fromkeys(key for row in tickets for key in row))
    writer = csv.DictWriter(rows, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for row in tickets:
        writer.writerow({key: "|".join(value) if isinstance(value, list) else value for key, value in row.items()})
    emit(root, "historical/maintenance_tickets.csv", rows.getvalue(), overwrite)


def main():
    args = parser(__doc__, writable=True).parse_args()
    records, _ = build_dataset()
    write_dataset(args.output, records, args.overwrite)
    print(f"Wrote {sum(map(len, records.values()))} synthetic records in {len(records)} collections to {args.output}.")


if __name__ == "__main__":
    run(main)
