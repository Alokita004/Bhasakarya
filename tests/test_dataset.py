import copy

import pytest

from dataset_common import COUNTS, DEFAULT_DATA, read_json, read_collection
from dataset_schema import schema_definitions
from run_dataset_pipeline import generate
from validate_dataset import load_records, relationships, validate, validate_knowledge, verify_scenarios


def test_checked_in_dataset():
    result = validate(DEFAULT_DATA)
    assert result["status"] == "PASS"
    assert result["counts"] == COUNTS
    assert result["knowledge"] == {"sop":10,"policy":5,"manual":5,"ticket":100,"pdf":20}
    assert result["verified_scenario_preconditions"] == 23
    assert result["future_business_behavior"] == "NOT VERIFIED"


def test_reproducibility_and_safe_output(tmp_path):
    generate(tmp_path)
    assert read_json(tmp_path / "manifests/release.json") == read_json(DEFAULT_DATA / "manifests/release.json")
    assert generate(tmp_path) == read_json(DEFAULT_DATA / "manifests/validation.json")
    file = tmp_path / "firestore/plants.json"
    file.write_text("protected text\n",encoding="utf-8")
    with pytest.raises(ValueError,match="--overwrite"):
        generate(tmp_path)
    assert file.read_text(encoding="utf-8") == "protected text\n"


def test_duplicate_ids_are_rejected(tmp_path):
    file = tmp_path / "firestore/plants.json"
    file.parent.mkdir()
    file.write_text('{"collection":"plants","schema_version":1,"documents":[{"id":"plant-a","data":{}},{"id":"plant-a","data":{}}]}')
    with pytest.raises(ValueError,match="Duplicate"):
        read_collection(tmp_path,"plants")


@pytest.fixture(scope="module")
def records():
    return load_records(DEFAULT_DATA)


@pytest.mark.parametrize(("collection","key","field","value","error"), [
    ("equipment", "a-c-07", "assigned_technician_id", "missing", "Dangling reference"),
    ("parts", "sp-001", "supplier_ids", ["missing"], "supplier mapping"),
    ("inventory", "wh-a-01~sp-001", "warehouse_id", "wh-c-01", "warehouse outside"),
    ("inventory", "wh-a-01~sp-007", "available_quantity", 2, "inventory or reservation invariant"),
    ("stock_reservations", "sr-1001", "status", "released", "inventory or reservation invariant"),
    ("maintenance_tickets", "t-1001", "resolved_at", "2024-01-01T00:00:00Z", "ticket status and dates"),
    ("employees", "demo-a-01", "auth_uid", "demo-x-99", "invalid Auth UID"),
])
def test_relationship_failures(records,collection,key,field,value,error):
    candidate = copy.deepcopy(records)
    candidate[collection][key][field] = value
    with pytest.raises(ValueError,match=error):
        relationships(candidate)


def test_pdf_and_citation_checks(tmp_path,records):
    import shutil

    assert validate_knowledge(DEFAULT_DATA,records)[0]["pdf"] == 20
    shutil.copytree(DEFAULT_DATA / "knowledge",tmp_path / "knowledge")
    shutil.copytree(DEFAULT_DATA / "manifests",tmp_path / "manifests")
    (tmp_path / "knowledge/sops/doc-001-r1.pdf").write_bytes(b"not a PDF")
    with pytest.raises(ValueError,match="PDF checksum"):
        validate_knowledge(tmp_path,records)


def test_mandatory_scenarios(records):
    assert verify_scenarios(DEFAULT_DATA,records) == 23


def test_schema_requires_status_and_valid_enums(records):
    from jsonschema import Draft202012Validator
    validator = Draft202012Validator(schema_definitions()["$defs"]["maintenance_tickets"])
    row = dict(records["maintenance_tickets"]["t-1001"])
    row["status"] = "made_up"
    assert not validator.is_valid(row)
    del row["status"]
    assert not validator.is_valid(row)
