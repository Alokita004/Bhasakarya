import base64
import json
import os
from uuid import uuid4

import pytest

from dataset_common import COUNTS, DEFAULT_DATA, read_collection
from local_emulators import EmulatorError, LocalConfig, PROJECT
from seed_auth_users import Auth, demo_password, seed as seed_users
from seed_firestore import Firestore, seed as seed_firestore

pytestmark = pytest.mark.emulator
FULL = os.environ.get("BHASHA_RUN_EMULATOR_TESTS") == "1"
AUTH_ONLY = os.environ.get("BHASHA_RUN_AUTH_TESTS") == "1"
requires_full = pytest.mark.skipif(not FULL, reason="Start and seed both emulators, then set BHASHA_RUN_EMULATOR_TESTS=1.")
requires_auth = pytest.mark.skipif(not (FULL or AUTH_ONLY), reason="Start and seed Auth, then set BHASHA_RUN_AUTH_TESTS=1.")


@pytest.fixture(scope="module")
def services():
    config = LocalConfig.from_env()
    return config, Firestore(config), Auth(config)


@requires_full
def test_reference_readback(services):
    _, store, _ = services
    asset = store.get("equipment","a-c-07")
    assert asset["asset_code"] == "C-07" and asset["plant_id"] == "plant-a"
    assert store.get("equipment","a-c-08")["part_ids"] != asset["part_ids"]
    assert store.get("equipment","a-missing") is None
    for name, count in COUNTS.items():
        expected = read_collection(DEFAULT_DATA,name)
        present = store.all(name)
        assert len(expected) == count and expected.keys() <= present.keys()


@requires_full
def test_inventory_availability(services):
    _, store, _ = services
    rows = store.all("inventory")
    assert rows["wh-a-01~sp-002"]["available_quantity"] == 8
    assert rows["wh-a-01~sp-003"]["available_quantity"] == 1
    assert rows["wh-a-01~sp-007"]["on_hand"] == rows["wh-a-01~sp-007"]["reserved"] == 3
    for part, expected in [("sp-001",{"plant-a":0,"plant-b":4,"plant-c":2}),
                           ("sp-004",{"plant-a":0,"plant-b":0,"plant-c":0})]:
        assert {plant:sum(row["on_hand"]-row["reserved"] for row in rows.values()
                          if row["part_id"] == part and row["plant_id"] == plant)
                for plant in expected} == expected


@pytest.mark.parametrize(("uid","role"), [
    ("demo-a-01","technician"),("demo-a-04","supervisor"),("demo-a-05","administrator"),
])
@requires_auth
def test_auth_login_and_local_token_verification(services,uid,role):
    _, _, auth = services
    employee = read_collection(DEFAULT_DATA,"employees")[uid]
    account = auth.lookup(uids=[uid])[uid]
    assert employee["role"] == role and account["email"] == employee["email"]
    result = auth.sign_in(employee["email"],demo_password())
    assert result["localId"] == uid
    token = result["idToken"]
    claims = json.loads(base64.urlsafe_b64decode(token.split(".")[1] + "==="))
    assert claims["aud"] == PROJECT and claims["iss"] == f"https://securetoken.google.com/{PROJECT}" and claims["sub"] == uid
    assert auth.verify_token(token)["localId"] == uid


@requires_auth
def test_uid_consistency_and_disabled_emulator_account(services):
    _, _, auth = services
    employees = read_collection(DEFAULT_DATA,"employees")
    accounts = auth.lookup(uids=list(employees))
    assert set(accounts) == set(employees)
    assert all(uid == employees[uid]["auth_uid"] and account["email"] == employees[uid]["email"]
               for uid,account in accounts.items())
    with pytest.raises(EmulatorError,match="USER_DISABLED"):
        auth.sign_in(employees["demo-c-03"]["email"],demo_password())
    with pytest.raises(EmulatorError):
        auth.verify_token("invalid-local-token")


@requires_auth
def test_auth_seed_idempotence(services):
    config, _, _ = services
    assert seed_users(DEFAULT_DATA,config) == {"created":0,"verified":15,"preserved":15,"disabled":1}


@requires_full
def test_firestore_client_rules_and_auth_linkage(services):
    config, store, auth = services
    employees = store.all("employees")
    accounts = auth.lookup(uids=list(read_collection(DEFAULT_DATA,"employees")))
    assert all(uid == employees[uid]["auth_uid"] and account["email"] == employees[uid]["email"]
               for uid,account in accounts.items())
    token = auth.sign_in(employees["demo-a-01"]["email"],demo_password())["idToken"]
    key = f"test-{uuid4().hex}"
    for client_token in (None,token):
        client = Firestore(config,client_token)
        with pytest.raises(EmulatorError,match="PERMISSION_DENIED"):
            client.get("equipment","a-c-07")
        try:
            with pytest.raises(EmulatorError,match="PERMISSION_DENIED"):
                client.create_many("work_orders",{key:{"version":0}})
        finally:
            if store.get("work_orders",key) is not None:
                store.delete_test_record("work_orders",key)


@requires_full
def test_temporary_records_and_idempotent_seed(services):
    config, store, _ = services
    created = []
    fixtures = (("work_orders","wo-1001"),("transfer_requests","tr-1001"),
                ("procurement_requests","pr-1001"),("inventory","wh-a-01~sp-002"))
    try:
        for collection, fixture in fixtures:
            key = f"test-{uuid4().hex}"
            data = dict(store.get(collection,fixture))
            data["version"] += 3
            store.create_many(collection,{key:data})
            created.append((collection,key,data))
            assert store.get(collection,key) == data
            with pytest.raises(EmulatorError):
                store.create_many(collection,{key:{"version":0}})
            assert store.get(collection,key) == data
        stats = seed_firestore(DEFAULT_DATA,config,report=lambda _:None)
        assert sum(row["created"] for row in stats.values()) == 0
        for collection,key,data in created:
            assert stats[collection]["additional"] >= 1
            assert store.get(collection,key) == data
    finally:
        for collection,key,_ in created:
            store.delete_test_record(collection,key)
