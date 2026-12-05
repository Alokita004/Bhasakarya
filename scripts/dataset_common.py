"""Shared dataset paths, serialization, and time conventions."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = ROOT / "datasets"
DATE = datetime(2026, 11, 30, 10, tzinfo=timezone.utc)
SEED = 2703
VERSION = 1
ROLES = ("technician", "supervisor", "administrator")

# Insertion order is also the initial import order. Cyclic links are fixture metadata.
COUNTS = {
    "plants": 3, "warehouses": 6, "equipment": 20, "parts": 50,
    "suppliers": 10, "supplier_parts": 100, "employees": 15, "inventory": 300,
    "equipment_parts": 60, "compatible_parts": 15, "knowledge_documents": 120,
    "maintenance_tickets": 100, "pending_actions": 55, "work_orders": 30,
    "transfer_requests": 10, "procurement_requests": 10, "stock_reservations": 4,
    "audit_logs": 50,
}
TIMESTAMPS = {
    "created_at", "updated_at", "observed_at", "last_maintenance_at",
    "next_maintenance_at", "approved_at", "opened_at", "resolved_at",
    "expires_at", "confirmed_at", "reviewed_at", "occurred_at",
}

def utc(value):
    return value.isoformat(timespec="seconds").replace("+00:00", "Z")

def checksum(content):
    return hashlib.sha256(content).hexdigest()

def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()

def emit(root, name, data, overwrite=False):
    target = root / name
    root = root.resolve()
    if not target.resolve().is_relative_to(root) or target.is_symlink():
        raise ValueError(f"Output path escapes dataset root: {name}")
    content = data if isinstance(data, bytes) else data.encode("utf-8")
    if target.is_file():
        if target.read_bytes() == content:
            return
        if not overwrite:
            raise ValueError(f"Different file exists at {target}. Use a new output directory or --overwrite.")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)

def emit_json(root, name, value, overwrite=False):
    emit(root, name, json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", overwrite)

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def envelope(collection, records):
    return {"collection": collection, "schema_version": VERSION,
            "documents": [{"id": key, "data": value} for key, value in sorted(records.items())]}

def read_collection(root, name):
    doc = read_json(root / "firestore" / f"{name}.json")
    if (not isinstance(doc, dict) or set(doc) != {"collection", "schema_version", "documents"}
            or doc["collection"] != name or doc["schema_version"] != VERSION
            or not isinstance(doc["documents"], list)):
        raise ValueError(f"Invalid envelope for {name}")
    records = {}
    for entry in doc["documents"]:
        if (not isinstance(entry, dict) or set(entry) != {"id", "data"}
                or not isinstance(entry["id"], str) or not isinstance(entry["data"], dict)
                or entry["id"] in records):
            raise ValueError(f"Duplicate or malformed record in {name}")
        records[entry["id"]] = entry["data"]
    return records

def parser(description, *, writable=False):
    options = argparse.ArgumentParser(description=description)
    options.add_argument("--output", "--datasets", type=Path, default=DEFAULT_DATA, metavar="DIR")
    if writable:
        options.add_argument("--overwrite", action="store_true", help="Replace changed generated files.")
    return options

def run(main):
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(f"Error: {error}") from error
