"""Validate counts, schemas, provenance, references, PDFs, and scenario preconditions."""
import csv
from collections import Counter
from datetime import datetime
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from dataset_common import COUNTS, DATE, ROLES, VERSION, canonical, checksum, emit_json, parser, read_collection, read_json, run, utc
from dataset_schema import schema_definitions, verify_key
from generate_knowledge_documents import DISCLAIMER
from scenario_fixtures import scenario_manifest

BUSINESS = {"work_order":"work_orders", "stock_transfer":"transfer_requests",
            "procurement":"procurement_requests", "stock_reservation":"stock_reservations"}


def check(condition, error):
    if not condition:
        raise ValueError(error)


def load_records(root):
    expected_schema = schema_definitions()
    check(read_json(root / "schemas/firestore-records.schema.json") == expected_schema, "Published Firestore schema differs from validator")
    records = {name: read_collection(root, name) for name in COUNTS}
    formats = FormatChecker()
    for collection, rows in records.items():
        check(len(rows) == COUNTS[collection], f"{collection}: expected {COUNTS[collection]}, read {len(rows)}")
        validator = Draft202012Validator(expected_schema["$defs"][collection], format_checker=formats)
        for key, data in rows.items():
            check(verify_key(key), f"Invalid document ID: {collection}/{key}")
            for error in validator.iter_errors(data):
                field = ".".join(map(str, error.path)) or "<record>"
                raise ValueError(f"{collection}/{key} {field}: {error.message}")
            if "updated_at" in data:
                check(instant(data["created_at"]) <= instant(data["updated_at"]), f"{key}: invalid update time")
    return records


def instant(timestamp):
    if not isinstance(timestamp, str):
        raise ValueError("Expected a UTC timestamp")
    return datetime.fromisoformat(timestamp)


def relationships(records):
    def get(collection, key):
        check(key in records[collection], f"Dangling reference: {collection}/{key}")
        return records[collection][key]

    def employee(uid, plant, role=None):
        row = get("employees", uid)
        check(plant in row["plant_ids"], f"{uid}: invalid employee plant scope {plant}")
        if role:
            check(row["role"] == role, f"{uid}: expected role {role}")
        return row

    def warehouse(key, plant):
        check(get("warehouses", key)["plant_id"] == plant, f"{key}: warehouse outside {plant}")

    for collection, columns in {"plants":("code",), "warehouses":("plant_id","code"),
          "equipment":("plant_id","asset_code"), "parts":("sku",), "suppliers":("code",),
          "employees":("employee_code",), "maintenance_tickets":("ticket_code",)}.items():
        values = {tuple(row[column] for column in columns) for row in records[collection].values()}
        check(len(values) == len(records[collection]), f"{collection}: duplicate display key")

    check(Counter(row["plant_id"] for row in records["warehouses"].values()) ==
          {plant:2 for plant in records["plants"]}, "Expected two warehouses per plant")
    check(len({row["email"] for row in records["employees"].values()}) == 15, "Duplicate demo email")
    for uid, row in records["employees"].items():
        check(uid == row["auth_uid"] and len(row["plant_ids"]) == 1, f"{uid}: invalid Auth UID or plant assignment")
        get("plants", row["plant_ids"][0])
    scope_roles = Counter((row["plant_ids"][0], row["role"]) for row in records["employees"].values())
    check(all(scope_roles[(plant, role)] > 0 for plant in records["plants"] for role in ROLES),
          "Each plant requires all three employee roles")
    for key, row in records["equipment"].items():
        plant = get("plants", row["plant_id"])
        technician = employee(row["assigned_technician_id"], row["plant_id"], "technician")
        check(technician["active"], f"{key}: inactive assigned technician")
        check(instant(row["last_maintenance_at"]) <= DATE < instant(row["next_maintenance_at"]), f"{key}: maintenance dates")
        check(row["nameplate"] == {**{field:row[field] for field in ("asset_code","serial_number","model")},
                                   "plant_code":plant["code"]}, f"{key}: inconsistent nameplate")
        check(row["knowledge_document_ids"], f"{key}: missing related knowledge")
        for part_id in row["part_ids"]:
            get("parts", part_id)
            get("equipment_parts", f"{key}~{part_id}")
        for knowledge_id in row["knowledge_document_ids"]:
            check(key in get("knowledge_documents", knowledge_id)["equipment_ids"], f"{key}: document scope")
    for key, row in records["equipment_parts"].items():
        equipment_id, part_id = row["equipment_id"], row["part_id"]
        check(key == f"{equipment_id}~{part_id}" and part_id in get("equipment", equipment_id)["part_ids"],
              f"{key}: invalid equipment mapping")
    for key, row in records["compatible_parts"].items():
        equipment_id, primary, alternative = (row[prop] for prop in ("equipment_id", "primary_part_id", "alternative_part_id"))
        asset = get("equipment", equipment_id)
        employee(row["approved_by"], asset["plant_id"], "supervisor")
        check(key == f"{equipment_id}~{primary}~{alternative}" and primary != alternative
              and {primary,alternative} <= set(asset["part_ids"]) and row["status"] == "approved",
              f"{key}: invalid compatibility")
    for key, row in records["supplier_parts"].items():
        supplier_id, part_id = row["supplier_id"], row["part_id"]
        check(key == f"{supplier_id}~{part_id}" and part_id in get("suppliers",supplier_id)["supplied_part_ids"]
              and supplier_id in get("parts",part_id)["supplier_ids"], f"{key}: inconsistent supplier mapping")
    for part_id, row in records["parts"].items():
        for supplier_id in row["supplier_ids"]:
            get("supplier_parts",f"{supplier_id}~{part_id}")
    for supplier_id, row in records["suppliers"].items():
        for part_id in row["supplied_part_ids"]:
            get("supplier_parts",f"{supplier_id}~{part_id}")

    reserved = Counter()
    for row in records["stock_reservations"].values():
        if row["status"] == "active":
            reserved[(row["warehouse_id"],row["part_id"])] += row["quantity"]
    for key, row in records["inventory"].items():
        pair = row["warehouse_id"], row["part_id"]
        warehouse(pair[0], row["plant_id"])
        get("parts", pair[1])
        check(key == "~".join(pair) and row["available_quantity"] == row["on_hand"] - row["reserved"]
              and 0 <= row["reserved"] <= row["on_hand"] and row["reserved"] == reserved[pair]
              and instant(row["observed_at"]) <= DATE, f"{key}: inventory or reservation invariant")
    check(set(records["inventory"]) == {f"{wh}~{part}" for wh in records["warehouses"] for part in records["parts"]},
          "Inventory must cover all warehouse and part pairs")
    for key, row in records["maintenance_tickets"].items():
        asset = get("equipment", row["equipment_id"])
        check(asset["plant_id"] == row["plant_id"] and set(row["part_ids"]) <= set(asset["part_ids"]), f"{key}: ticket scope")
        employee(row["reported_by"], row["plant_id"])
        employee(row["assigned_technician_id"], row["plant_id"], "technician")
        resolved = row.get("resolved_at")
        check((row["status"] == "open" and not resolved and "resolution" not in row)
              or (row["status"] != "open" and resolved and "resolution" in row
                  and instant(row["opened_at"]) < instant(resolved) <= DATE), f"{key}: ticket status and dates")
        doc = get("knowledge_documents",row["document_id"])
        check(doc["kind"] == "ticket" and doc["equipment_ids"] == [row["equipment_id"]]
              and doc["part_ids"] == row["part_ids"], f"{key}: ticket document linkage")
        for doc_id in row["related_document_ids"]:
            check(row["equipment_id"] in get("knowledge_documents",doc_id)["equipment_ids"], f"{key}: related knowledge scope")

    for kind, collection in BUSINESS.items():
        for key, row in records[collection].items():
            plant = row["plant_id"]
            employee(row["requested_by"], plant)
            action = get("pending_actions",row["action_id"])
            check(action["record_id"] == key and action["kind"] == kind and action["status"] == "succeeded"
                  and action["plant_id"] == plant and action["owner_uid"] == row["requested_by"]
                  and all(row.get(field) == value for field,value in action["payload"].items()),
                  f"{key}: action linkage")
            if kind == "work_order":
                asset = get("equipment",row["equipment_id"])
                check(asset["plant_id"] == plant, f"{key}: equipment scope")
                if "source_ticket_id" in row:
                    ticket = get("maintenance_tickets", row["source_ticket_id"])
                    check(ticket["equipment_id"] == row["equipment_id"]
                          and instant(ticket["opened_at"]) <= instant(row["created_at"]), f"{key}: source ticket")
            else:
                part = get("parts",row["part_id"])
                if kind == "stock_transfer":
                    destination = row["destination_warehouse_id"]
                    warehouse(destination, plant)
                    sources = {line["source_warehouse_id"] for line in row["lines"]}
                    check(len(sources) == len(row["lines"]) and destination not in sources
                          and sum(line["quantity"] for line in row["lines"]) == row["quantity"], f"{key}: invalid transfer lines")
                    for source in sources:
                        get("warehouses",source)
                else:
                    warehouse(row["warehouse_id"], plant)
                    if "supplier_id" in row:
                        check(row["supplier_id"] in part["supplier_ids"], f"{key}: supplier cannot supply requested spare")
                    if "work_order_id" in row:
                        check(get("work_orders",row["work_order_id"])["plant_id"] == plant, f"{key}: linked work-order scope")

    for key, row in records["pending_actions"].items():
        employee(row["owner_uid"], row["plant_id"])
        hashed = {field:row[field] for field in ("kind","plant_id","context_version","payload")}
        check(checksum(canonical(hashed)) == row["payload_hash"], f"{key}: invalid action payload hash")
        check(instant(row["created_at"]) <= instant(row["confirmed_at"]) <= instant(row["expires_at"]),
              f"{key}: action date ordering")
        if row["kind"] in {"stock_transfer","procurement"}:
            check(row["approval_required"], f"{key}: restricted action lacks approval requirement")
        if row["status"] == "succeeded":
            check(get(BUSINESS[row["kind"]],row["record_id"])["action_id"] == key, f"{key}: linked receipt")
            if row["approval_required"]:
                employee(row["reviewed_by"], row["plant_id"], "supervisor")
                check(row["reviewed_by"] != row["owner_uid"] and
                      instant(row["confirmed_at"]) <= instant(row["reviewed_at"]) <= instant(row["expires_at"]),
                      f"{key}: invalid approval")
        else:
            check(row["status"] == "awaiting_approval" and "record_id" not in row and "reviewed_by" not in row
                  and row["approval_required"], f"{key}: invalid uncommitted fixture")
            warehouse(row["payload"]["warehouse_id"],row["plant_id"])
            get("parts",row["payload"]["part_id"])

    for row in records["audit_logs"].values():
        actor = employee(row["actor_uid"], row["plant_id"])
        action = get("pending_actions",row["action_id"])
        record = get(BUSINESS[action["kind"]],row["record_id"])
        check(row["actor_role"] == actor["role"] and record["action_id"] == row["action_id"]
              and row["plant_id"] == record["plant_id"] and row["details"]["kind"] == action["kind"]
              and row["occurred_at"] == record["created_at"], f"{row['request_id']}: invalid audit linkage")


def safe_file(root, relative, directory):
    path = Path(relative)
    check(bool(path.parts) and not path.is_absolute() and path.parts[0] == directory
          and ".." not in path.parts, f"Invalid path: {relative}")
    absolute = (root / path).resolve()
    check(absolute.is_relative_to((root / directory).resolve()) and absolute.is_relative_to(root.resolve())
          and absolute.is_file(), f"Missing or unsafe file: {relative}")
    return absolute


def validate_knowledge(root, records):
    content = read_json(root / "manifests/knowledge.json")
    check(content["schema_version"] == VERSION, "Invalid knowledge manifest version")
    entries = content["documents"]
    seen, files = set(), set()
    counts = Counter()
    for entry in entries:
        key = f"{entry['document_id']}~{entry['version']}"
        row = records["knowledge_documents"].get(key)
        check(row and key not in seen, f"Unknown or duplicate knowledge entry: {key}")
        seen.add(key)
        for field in ("title","document_id","plant_ids","equipment_ids","part_ids","checksum"):
            check(entry[field] == row[field], f"{key}: inconsistent {field}")
        check(entry["document_type"] == row["kind"] and entry["access_roles"] == row["allowed_roles"]
              and entry["local_path"] == row["storage_key"] and entry["synthetic"] is True
              and entry["source_url"] is None and entry["indexing_status"] == "LOCAL_AVAILABLE"
              and entry["source_type"] == ("synthetic_ticket" if row["kind"] == "ticket" else "synthetic_authored")
              and set(row["allowed_roles"]) <= set(ROLES) and row["allowed_roles"], f"{key}: invalid provenance or roles")
        for field, collection in (("equipment_ids","equipment"),("plant_ids","plants"),("part_ids","parts"),
                                  ("policy_document_ids","knowledge_documents")):
            check(set(row[field]) <= records[collection].keys(), f"{key}: dangling {field}")
        for asset in row["equipment_ids"]:
            check(records["equipment"][asset]["plant_id"] in row["plant_ids"], f"{key}: asset outside document scope")
        for policy in row["policy_document_ids"]:
            check(records["knowledge_documents"][policy]["kind"] == "policy", f"{key}: invalid policy link")
        relative = entry["local_path"]
        path = safe_file(root,relative,"knowledge")
        text = path.read_text(encoding="utf-8")
        check(relative not in files and checksum(path.read_bytes()) == row["checksum"]
              and DISCLAIMER in text and text.startswith(f"# {row['title']}\n")
              and all(f"## {loc['section']}\n" in text for loc in row["locator_index"]), f"{key}: Markdown content or checksum")
        files.add(relative)
        counts[row["kind"]] += 1
        if row["kind"] != "ticket":
            relative = entry["pdf_path"]
            path = safe_file(root,relative,"knowledge")
            check(relative not in files and checksum(path.read_bytes()) == entry["pdf_checksum"], f"{key}: PDF checksum")
            try:
                reader = PdfReader(path)
                extracted = " ".join(" ".join(page.extract_text().split()) for page in reader.pages)
            except PdfReadError as error:
                raise ValueError(f"{key}: unreadable PDF") from error
            check(len(reader.pages) == 1 and row["title"] in extracted and DISCLAIMER in extracted
                  and all(loc.get("page") == 1 and loc["section"] in extracted for loc in row["locator_index"]),
                  f"{key}: PDF text extraction or citations failed")
            files.add(relative)
            counts["pdf"] += 1
    check(seen == records["knowledge_documents"].keys() and counts == {"sop":10,"policy":5,"manual":5,"ticket":100,"pdf":20},
          "Incomplete knowledge documents")
    return dict(counts), files


def scenario_facts(records, item):
    inputs = item["inputs"]
    equipment = records["equipment"].get(inputs.get("equipment_id"))
    part = inputs.get("part_id")
    warehouse = inputs.get("warehouse_id")
    actor = records["employees"].get(inputs.get("actor_uid"), {})
    action = records["pending_actions"].get(inputs.get("action_id"), {})
    corrected = records["equipment"].get(inputs.get("corrected_equipment_id"))
    stock = records["inventory"].get(f"{warehouse}~{part}", {})
    stock_rows = [row for row in records["inventory"].values() if row["part_id"] == part]
    route = sorted((row for row in stock_rows if row["plant_id"] != stock.get("plant_id")
                    and row["available_quantity"] > 0),
                   key=lambda row: (-row["available_quantity"],row["warehouse_id"]))
    alternatives = sorted(row["alternative_part_id"] for row in records["compatible_parts"].values()
                          if row["equipment_id"] == inputs.get("equipment_id")
                          and row["primary_part_id"] == part and row["status"] == "approved")
    tickets = [records["maintenance_tickets"][key] for key in inputs.get("ticket_ids",[])]
    if equipment and part:
        check(part in equipment["part_ids"], f"Scenario {item['id']}: part not mapped to equipment")
    if equipment and warehouse:
        check(records["warehouses"][warehouse]["plant_id"] == equipment["plant_id"], f"Scenario {item['id']}: warehouse scope")
    if action and actor:
        check(action["plant_id"] in actor["plant_ids"], f"Scenario {item['id']}: actor/action scope")
    return {
        "available_local": stock.get("available_quantity"), "on_hand": stock.get("on_hand"), "reserved":stock.get("reserved"),
        "available_global": sum(row["available_quantity"] for row in stock_rows),
        "plant_totals": {p:sum(row["available_quantity"] for row in stock_rows if row["plant_id"] == p) for p in records["plants"]},
        "ranked_remote": [row["warehouse_id"] for row in route],
        "alternatives": alternatives,
        "alternative_local": max((records["inventory"][f"{warehouse}~{alt}"]["available_quantity"] for alt in alternatives), default=0),
        "equipment_context_distinct": bool(equipment and corrected and equipment["part_ids"] != corrected["part_ids"]
                                            and equipment["knowledge_document_ids"] != corrected["knowledge_document_ids"]),
        "equipment_exists": equipment is not None, "actor_role":actor.get("role"), "actor_active":actor.get("active"),
        "action_status": action.get("status"), "document_exists": inputs.get("document_id") in records["knowledge_documents"],
        "actors_active": all(records["employees"][uid]["active"] for uid in inputs.get("actors", [])),
        "conflicting_tickets": len(tickets) == 2 and tickets[0]["equipment_id"] == tickets[1]["equipment_id"] == inputs.get("equipment_id")
                               and "thermal buildup" in tickets[0]["description"] and "sensor reporting fault" in tickets[1]["description"],
        "nameplate_matches": sum(row["serial_number"] == inputs.get("nameplate_serial") and row["plant_id"] == inputs.get("plant_id")
                                 for row in records["equipment"].values()),
        "criticality": (equipment or {}).get("criticality"),
        "observation_age_days": (DATE - instant(stock["observed_at"])).days if stock else None,
    }


def verify_scenarios(root, records):
    manifest = read_json(root / "manifests/scenarios.json")
    check(manifest == scenario_manifest(), "Scenario manifest differs from the canonical scenarios")
    for item in manifest["scenarios"]:
        facts = scenario_facts(records,item)
        for name, expected in item["preconditions"].items():
            check(facts[name] == expected, f"Scenario {item['id']} {name}: expected {expected!r}, got {facts[name]!r}")
    return len(manifest["scenarios"])


def verify_history(root, records):
    expected = [{"id":key,**row} for key,row in sorted(records["maintenance_tickets"].items())]
    check(read_json(root / "historical/maintenance_tickets.json") == expected, "Historical JSON differs from Firestore tickets")
    with (root / "historical/maintenance_tickets.csv").open(encoding="utf-8",newline="") as stream:
        reader = csv.DictReader(stream)
        fields = set().union(*(set(row) for row in expected))
        check(set(reader.fieldnames or ()) == fields and len(reader.fieldnames) == len(fields), "Historical CSV field mismatch")
        rows = list(reader)
    check(len(rows) == len(expected), "Historical CSV count mismatch")
    for actual, row in zip(rows,expected):
        formatted = {field:"|".join(row[field]) if isinstance(row.get(field),list) else str(row.get(field,"")) for field in fields}
        check(actual == formatted, f"Historical CSV mismatch for {row['id']}")


def validate(root, *, release=True):
    records = load_records(root)
    relationships(records)
    docs, files = validate_knowledge(root, records)
    scenarios = verify_scenarios(root, records)
    verify_history(root, records)
    if release:
        from run_dataset_pipeline import release_manifest
        check(read_json(root / "manifests/release.json") == release_manifest(root, files), "Release manifest mismatch")
    return {"status":"PASS","data_origin":"synthetic","schema_version":VERSION,"fixture_reference_time":utc(DATE),
            "counts":{name:len(rows) for name,rows in records.items()},"knowledge":docs,
            "verified_scenario_preconditions":scenarios,"future_business_behavior":"NOT VERIFIED"}


def main():
    options = parser(__doc__)
    options.add_argument("--report", action="store_true", help="Refresh the generated validation report.")
    args = options.parse_args()
    try:
        report = validate(args.output)
    except (OSError, ValueError) as error:
        if args.report:
            emit_json(args.output,"manifests/validation.json",{"status":"FAIL","error":str(error)},True)
        raise
    if args.report:
        emit_json(args.output,"manifests/validation.json",report,True)
    print(f"PASS: {sum(report['counts'].values())} Firestore records, {report['knowledge']['pdf']} searchable PDFs, "
          f"{report['verified_scenario_preconditions']} scenario preconditions.")


if __name__ == "__main__":
    run(main)
