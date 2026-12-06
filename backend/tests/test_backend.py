import os
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from threading import Lock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from google.auth.credentials import AnonymousCredentials
from google.cloud import firestore

from backend.app.config import Settings
from backend.app.db.repository import FirestoreStore
from backend.app.dependencies import Services
from backend.app.errors import Problem, unavailable
from backend.app.main import create_app
from backend.app.security.identity import FirebaseIdentity, load_actor
from dataset_common import COUNTS, DATE, DEFAULT_DATA, TIMESTAMPS, read_collection
from local_emulators import Endpoint, LocalConfig
from seed_auth_users import Auth, demo_password

ENV = {"APP_ENV":"local","FIREBASE_PROJECT_ID":"demo-bhashakarya",
       "FIRESTORE_EMULATOR_HOST":"127.0.0.1:8080","FIREBASE_AUTH_EMULATOR_HOST":"127.0.0.1:9099"}
T = "demo-a-01"
T2 = "demo-a-02"
S = "demo-a-04"
ADMIN = "demo-a-05"
OTHER = "demo-b-01"
API = "/api/v1"
LIVE = os.getenv("BHASHA_RUN_BACKEND_EMULATOR_TESTS") == "1"
GEMINI = os.getenv("BHASHA_RUN_GEMINI_AGENT_TESTS") == "1"


class Memory:
    def __init__(self, data):
        self.data = data
        self.lock = Lock()

    def get(self, collection, key):
        return deepcopy(self.data.get(collection,{}).get(key))

    def query(self, collection, **filters):
        return [(key,deepcopy(row)) for key,row in self.data.get(collection,{}).items()
                if all(row.get(field) == value for field,value in filters.items())]

    def create(self, collection, key, row):
        rows = self.data.setdefault(collection,{})
        assert key not in rows
        rows[key] = deepcopy(row)

    def update(self, collection, key, row):
        self.data[collection][key].update(deepcopy(row))

    def atomic(self, callback):
        with self.lock:
            dataset = Memory(deepcopy(self.data))
            value = callback(dataset)
            self.data = dataset.data
            return value

    def ping(self):
        pass

    def close(self):
        pass


class StubIdentity:
    def verify(self, token):
        if token not in {T,T2,S,ADMIN,OTHER,"demo-c-03","missing"}:
            raise Problem(401,"INVALID_TOKEN","Invalid.")
        return token

    def ping(self):
        pass

    def close(self):
        pass


def test_judge_voice_allowance_is_independent_and_yields_to_recording(monkeypatch):
    from types import SimpleNamespace

    from backend.app.config import JUDGE_VOICE_UID
    from backend.app.ws.tickets import COLLECTION, FINAL_RELEASE_BUDGET, JUDGE_BUDGET, VoiceTickets

    now = datetime.now(timezone.utc)
    monkeypatch.setattr('backend.app.ws.tickets.now', lambda: now)
    employees = {uid: {'display_name': uid, 'active': True, 'role': 'technician', 'plant_ids': ['plant-a']}
                 for uid in (T, JUDGE_VOICE_UID)}
    recording = {'attempts': 2, 'recording_open': False}
    store = Memory({'employees': employees, COLLECTION: {FINAL_RELEASE_BUDGET: recording.copy()}})
    voice = VoiceTickets(store, max_active=1)
    origin = 'https://bhashakarya-hackathon.web.app'
    command = SimpleNamespace(plant_id='plant-a', session_id='judge-voice-context', context_version=0)

    def issue(uid):
        return voice.issue(load_actor(store, uid), command, origin, now + timedelta(minutes=10))['ticket']

    def denied(expected, function, *args):
        with pytest.raises(Problem) as error:
            function(*args)
        assert error.value.code == expected

    denied('FORBIDDEN', issue, JUDGE_VOICE_UID)
    store.create(COLLECTION, JUDGE_BUDGET, {'enabled': True, 'attempts': 18})
    ticket = issue(JUDGE_VOICE_UID)
    grant = voice.consume(ticket, origin, JUDGE_VOICE_UID)
    assert grant.lease_expires_at == now + timedelta(minutes=3)
    denied('VOICE_RATE_LIMIT', voice.consume, issue(JUDGE_VOICE_UID), origin, JUDGE_VOICE_UID)
    assert store.get(COLLECTION, JUDGE_BUDGET)['attempts'] == 18
    voice.reserve_trial_connection(grant)
    ticket = issue(JUDGE_VOICE_UID)
    store.update(COLLECTION, FINAL_RELEASE_BUDGET, {'recording_open': True})
    denied('VOICE_TRIAL_LIMIT', voice.reserve_trial_connection, grant)
    denied('VOICE_TRIAL_LIMIT', voice.consume, ticket, origin, JUDGE_VOICE_UID)
    voice.release(grant)
    denied('VOICE_TRIAL_LIMIT', issue, JUDGE_VOICE_UID)
    operator = voice.consume(issue(T), origin, T)
    assert store.get(COLLECTION, FINAL_RELEASE_BUDGET)['attempts'] == 2
    store.update(COLLECTION, FINAL_RELEASE_BUDGET, {'recording_open': False})
    voice.release(operator)

    # A new gateway instance sees the same durable count after reconnecting.
    restarted = VoiceTickets(store, max_active=1)
    grant = restarted.consume(issue(JUDGE_VOICE_UID), origin, JUDGE_VOICE_UID)
    restarted.reserve_trial_connection(grant)
    denied('VOICE_TRIAL_LIMIT', restarted.reserve_trial_connection, grant)
    denied('VOICE_TRIAL_LIMIT', issue, JUDGE_VOICE_UID)
    assert store.get(COLLECTION, JUDGE_BUDGET) == {'enabled': True, 'attempts': 20}
    assert store.get(COLLECTION, FINAL_RELEASE_BUDGET) == recording


def decode(row):
    return {key:datetime.fromisoformat(value) if key in TIMESTAMPS else value for key,value in row.items()}


@pytest.fixture(scope="module")
def settings():
    return Settings.from_env(ENV)


@pytest.fixture(scope="module")
def fixture_data():
    return {name:{key:decode(row) for key,row in read_collection(DEFAULT_DATA,name).items()} for name in COUNTS}


@pytest.fixture(params=[
    "memory",
    pytest.param("firestore",marks=[pytest.mark.emulator,pytest.mark.skipif(not LIVE,reason="Opt in to the local backend emulator tests.")]),
],scope="module")
def harness(request, settings, fixture_data):
    cleanup = None
    if request.param == "memory":
        store = Memory(deepcopy(fixture_data))
        identity = StubIdentity()
        tokens = {uid:uid for uid in (T,T2,S,ADMIN,OTHER,"demo-c-03","missing")}
    else:
        connection = LocalConfig.from_env()
        settings.activate_local()
        database = "test-p005-" + uuid4().hex[:16]
        client = firestore.Client(project=settings.project,database=database,credentials=AnonymousCredentials())
        store = FirestoreStore(client)
        cleanup = f"/emulator/v1/projects/{settings.project}/databases/{database}/documents"
        rows = [(collection,key,row) for collection,fixtures in fixture_data.items() for key,row in fixtures.items()]
        for start in range(0,len(rows),125):
            batch = client.batch()
            for collection,key,row in rows[start:start+125]:
                batch.create(client.collection(collection).document(key),row)
            batch.commit(timeout=15)
        identity = FirebaseIdentity(settings)
        auth = Auth(connection)
        tokens = {uid:auth.sign_in(fixture_data["employees"][uid]["email"],demo_password())["idToken"]
                  for uid in (T,T2,S,ADMIN,OTHER)}
    now = [DATE]
    services = Services(settings,store,identity,lambda:now[0])
    try:
        with TestClient(create_app(settings,services)) as client:
            yield client,services,tokens,now
    finally:
        if cleanup:
            Endpoint(8080).request("DELETE",cleanup,allowed=(200,204))


def headers(harness, user=T, key=None):
    result = {"Authorization":"Bearer "+harness[2][user]}
    if key:
        result["Idempotency-Key"] = str(key)
    return result


def post(harness, path, body, user=T, key=None):
    return harness[0].post(API+path,json=body,headers=headers(harness,user,key or uuid4()))


def get(harness, path, user=T):
    return harness[0].get(API+path,headers=headers(harness,user))


def propose(harness, kind="work_order", payload=None, user=T, **context):
    if payload is None:
        payload = {"equipment_id":"a-c-07","issue":"Overheating alarm","priority":"routine"}
    response = post(harness,"/actions",{"kind":kind,"plant_id":"plant-a","payload":payload,**context},user)
    assert response.status_code == 201,response.text
    return response.json()


def confirm(harness, action, user=T, key=None):
    return post(harness,f"/actions/{action['id']}/confirm",
        {"decision":"confirm","payload_hash":action["payload_hash"],"context_version":action["context_version"]},
        user,key)


def review(harness, action, user=S, decision="approve"):
    return post(harness,f"/actions/{action['id']}/approval",
                {"decision":decision,"payload_hash":action["payload_hash"],"reason":"Scoped inventory review"},user)


def test_health_and_profile(harness):
    client = harness[0]
    for route in ("/health","/ready","/health/live","/health/ready","/docs","/openapi.json"):
        response = client.get(route)
        assert response.status_code == 200,response.text
        assert response.headers["x-request-id"]
    for user,role in ((T,"technician"),(S,"supervisor"),(ADMIN,"administrator")):
        profile = get(harness,"/auth/me",user).json()
        assert profile["uid"] == user and profile["role"] == role
        assert set(profile) == {"uid","display_name","role","plant_ids","mode"}
    no_token = client.get(API+"/auth/me")
    assert no_token.status_code == 401
    assert no_token.json()["error"]["request_id"] == no_token.headers["x-request-id"]
    invalid = client.get(API+"/auth/me",headers={"Authorization":"Bearer invalid-token"})
    assert invalid.status_code == 401
    if "demo-c-03" in harness[2]:
        assert get(harness,"/auth/me","demo-c-03").status_code == 403
        assert get(harness,"/auth/me","missing").status_code == 403


def test_scoped_reads_and_citations(harness):
    assert get(harness,"/equipment/a-c-07").json()["asset_code"] == "C-07"
    assert get(harness,"/equipment/a-c-07",OTHER).status_code == 404
    assert get(harness,"/equipment?plant_id=plant-b").status_code == 403
    history = get(harness,"/equipment/a-c-07/history").json()["items"]
    assert len(history) == 5 and all(row.get("document_id") for row in history)
    first = get(harness,"/equipment?plant_id=plant-a&limit=1").json()
    cursor = first["next_cursor"]
    second = get(harness,f"/equipment?plant_id=plant-a&limit=1&cursor={cursor}").json()
    assert first["items"][0]["id"] != second["items"][0]["id"]
    assert get(harness,f"/equipment?plant_id=plant-a&q=Conveyor&cursor={cursor}").status_code == 400
    results = post(harness,"/knowledge/search",{"query":"C-07 garam overheating","plant_id":"plant-a","equipment_id":"a-c-07"})
    assert results.status_code == 200,results.text
    citation = results.json()["citations"][0]
    source = harness[0].get(citation["url"],headers=headers(harness))
    assert source.status_code == 200 and source.headers["content-type"].startswith("text/plain")
    assert citation["locator"]["section"] in source.text
    assert get(harness,"/knowledge/documents/doc-014/revisions/r1").status_code == 404
    assert get(harness,"/knowledge/documents/doc-014/revisions/r1",S).status_code == 200
    missing_results = post(harness,"/knowledge/search",{"query":"zqxunindexedglyph qvzwunknownseries",
        "plant_id":"plant-a","equipment_id":"a-c-07"})
    assert missing_results.status_code == 200 and missing_results.json() == {"citations":[]}


def test_stock_decisions(harness):
    cases = [
        ("sp-002","a-c-07",2,"stock_reservation"),
        ("sp-001","a-c-07",2,"stock_transfer"),
        ("sp-004","a-p-02",1,"procurement"),
        ("sp-005","a-c-08",2,"alternative"),
        ("sp-003","a-c-07",5,"stock_transfer"),
        ("sp-050",None,500,"unknown"),
    ]
    for part,equipment,quantity,expected in cases:
        body = {"plant_id":"plant-a","warehouse_id":"wh-a-01","part_id":part,
                "equipment_id":equipment,"quantity":quantity}
        response = post(harness,"/inventory/decisions",body)
        assert response.status_code == 200,response.text
        result = response.json()
        assert result["recommendation"] == expected,result
        if part == "sp-003":
            assert result["local_coverage"] == 1 and result["remote_coverage"] == 4
            assert [row["source_warehouse_id"] for row in result["lines"]] == ["wh-b-01","wh-c-01"]
        if part == "sp-005":
            assert result["alternative_part_id"] == "sp-006" and result["approval_required"]
    warehouses = get(harness,"/inventory?plant_id=plant-a&part_id=sp-001").json()["items"]
    assert {row["warehouse_id"]:row["available_qty"] for row in warehouses} == {
        "wh-a-01":0,"wh-a-02":0,"wh-b-01":4,"wh-b-02":0,"wh-c-01":2,"wh-c-02":0}
    reserved = get(harness,"/inventory?plant_id=plant-a&part_id=sp-007&warehouse_id=wh-a-01").json()["items"]
    assert reserved[0]["available_qty"] == 0


def test_work_order_confirmation_and_receipt(harness):
    store = harness[1].store
    action = propose(harness)
    assert store.get("work_orders","record-"+action["id"]) is None
    assert confirm(harness,action,T2).status_code == 404
    assert confirm(harness,action,S).status_code == 403
    assert get(harness,f"/actions/{action['id']}").json()["status"] == "proposed"
    key = uuid4()
    confirmed = confirm(harness,action,key=key)
    assert confirmed.status_code == 200,confirmed.text
    result = confirmed.json()
    assert result["status"] == "succeeded"
    record = get(harness,result["receipt"]["record_url"].removeprefix(API)).json()
    assert record["id"] == result["receipt"]["record_id"]
    assert record["payload"]["equipment_id"] == "a-c-07"
    assert confirm(harness,action,key=key).json() == result
    assert confirm(harness,{**action,"context_version":1},key=key).json()["error"]["code"] == "IDEMPOTENCY_MISMATCH"
    assert confirm(harness,action).status_code == 409
    assert get(harness,result["receipt"]["record_url"].removeprefix(API),T2).status_code == 404
    assert get(harness,f"/audit?plant_id=plant-a&action_id={action['id']}").status_code == 403
    audits = get(harness,f"/audit?plant_id=plant-a&action_id={action['id']}",S).json()["items"]
    events = [row for row in audits if row["event_type"] == "action_executed"]
    assert len(events) == 1 and events[0]["record_id"] == record["id"]
    assert get(harness,f"/activity?plant_id=plant-a&action_id={action['id']}",T2).status_code == 404


def test_transfer_procurement_and_approval(harness):
    store = harness[1].store
    cases = (
        ("stock_transfer",{"destination_warehouse_id":"wh-a-01","equipment_id":"a-c-07","part_id":"sp-001","quantity":2},"transfer_requests"),
        ("procurement",{"warehouse_id":"wh-a-01","equipment_id":"a-p-02","part_id":"sp-004","quantity":1,"reason":"Filter service"},"procurement_requests"),
    )
    for kind,payload,collection in cases:
        action = propose(harness,kind,payload)
        request = confirm(harness,action)
        assert request.status_code == 202,request.text
        assert request.json()["status"] == "awaiting_approval"
        assert store.get(collection,"record-"+action["id"]) is None
        assert review(harness,action,T).status_code == 403
        assert review(harness,action,ADMIN).status_code == 403
        assert review(harness,action,OTHER).status_code == 404
        assert get(harness,f"/actions/{action['id']}").json()["status"] == "awaiting_approval"
        assert store.get(collection,"record-"+action["id"]) is None
        queue = get(harness,"/approvals?plant_id=plant-a",S).json()["items"]
        assert action["id"] in {item["id"] for item in queue}
        approved = review(harness,action)
        assert approved.status_code == 200,approved.text
        row = store.get(collection,approved.json()["receipt"]["record_id"])
        assert row["requested_by"] == T and row["status"] == "requested"
        if kind == "stock_transfer":
            assert row["lines"] == [{"source_warehouse_id":"wh-b-01","quantity":2}]
            assert row["destination_warehouse_id"] == "wh-a-01"
        else:
            assert row["quantity"] == 1 and row["part_id"] == "sp-004"
        events = get(harness,f"/audit?plant_id=plant-a&action_id={action['id']}",S).json()["items"]
        assert sum(row["event_type"] == "action_executed" for row in events) == 1


def test_cancel_expiry_context_and_rejection(harness):
    _,services,_,now = harness
    cancelled = propose(harness)
    assert post(harness,f"/actions/{cancelled['id']}/cancel",{}).json()["status"] == "cancelled"
    assert confirm(harness,cancelled).status_code == 409
    assert services.store.get("work_orders","record-"+cancelled["id"]) is None
    expired = propose(harness)
    now[0] += timedelta(minutes=11)
    try:
        assert confirm(harness,expired).status_code == 410
        assert get(harness,f"/actions/{expired['id']}").json()["status"] == "expired"
    finally:
        now[0] = DATE
    actor = load_actor(services.store,T)
    session_id = services.contexts.open(actor,"plant-a","a-c-07")
    stale = propose(harness,session_id=session_id,context_version=0)
    assert services.contexts.revise(actor,session_id,0,input_pending=True) == 0
    assert confirm(harness,stale).json()["error"]["code"] == "CONTEXT_PENDING"
    assert get(harness,f"/actions/{stale['id']}").json()["status"] == "proposed"
    assert services.contexts.revise(actor,session_id,0,"a-c-08") == 1
    assert get(harness,f"/actions/{stale['id']}").json()["status"] == "invalidated"
    assert confirm(harness,stale).json()["error"]["code"] == "STALE_CONTEXT"
    assert get(harness,f"/actions/{stale['id']}").json()["status"] == "invalidated"
    action = propose(harness,"stock_reservation",
        {"warehouse_id":"wh-a-01","equipment_id":"a-c-08","part_id":"sp-006","primary_part_id":"sp-005","quantity":1})
    assert confirm(harness,action).status_code == 202
    rejected = review(harness,action,decision="reject")
    assert rejected.json()["status"] == "rejected",rejected.text
    assert services.store.get("stock_reservations","record-"+action["id"]) is None


def test_concurrent_reservation_never_oversells(harness):
    payload = {"equipment_id":"a-c-07","warehouse_id":"wh-a-01","part_id":"sp-003","quantity":1}
    left = propose(harness,"stock_reservation",payload,T)
    right = propose(harness,"stock_reservation",payload,T2)
    with ThreadPoolExecutor(max_workers=2) as workers:
        responses = [workers.submit(confirm,harness,action,user) for action,user in ((left,T),(right,T2))]
        replies = [job.result() for job in responses]
    assert sorted(reply.status_code for reply in replies) == [200,409], [reply.text for reply in replies]
    stock = harness[1].store.get("inventory","wh-a-01~sp-003")
    assert stock["reserved"] == 1 and stock["available_quantity"] == 0
    created = harness[1].store.query("stock_reservations",warehouse_id="wh-a-01",part_id="sp-003")
    assert len(created) == 1
    winner = next(reply.json() for reply in replies if reply.status_code == 200)
    assert created[0][0] == winner["receipt"]["record_id"]
    audit = get(harness,f"/audit?plant_id=plant-a&action_id={winner['id']}",S).json()["items"]
    executions = [event for event in audit if event["event_type"] == "action_executed"]
    assert len(executions) == 1 and executions[0]["record_id"] == created[0][0]


def test_approval_rechecks_stock_and_rejects_invalid_quantities(harness):
    store = harness[1].store
    payload = {"destination_warehouse_id":"wh-a-01","equipment_id":"a-c-07","part_id":"sp-001","quantity":2}
    invalid = post(harness,"/actions",{"kind":"stock_transfer","plant_id":"plant-a","payload":{**payload,"quantity":0}})
    assert invalid.status_code == 422
    action = propose(harness,"stock_transfer",payload)
    assert confirm(harness,action).status_code == 202
    stock_id = "wh-b-01~sp-001"
    original = store.get("inventory",stock_id)
    store.atomic(lambda tx: tx.update("inventory",stock_id,{"on_hand":0,"available_quantity":0}))
    try:
        answer = review(harness,action)
        assert answer.status_code == 409 and answer.json()["error"]["code"] == "STOCK_CHANGED",answer.text
        assert store.get("transfer_requests","record-"+action["id"]) is None
        assert get(harness,f"/actions/{action['id']}").json()["status"] == "invalidated"
    finally:
        store.atomic(lambda tx: tx.update("inventory",stock_id,original))


def test_config_and_readiness_failure(settings):
    for values in (
        {"FIREBASE_PROJECT_ID":"other"},
        {"FIREBASE_AUTH_EMULATOR_HOST":""},
        {"FIRESTORE_EMULATOR_HOST":"example.com:8080"},
        {"GOOGLE_APPLICATION_CREDENTIALS":"key.json"},
        {"APP_ENV":"cloud"},
    ):
        with pytest.raises(ValueError):
            Settings.from_env({**ENV,**values})

    class Down(Memory):
        def ping(self):
            raise unavailable()

    services = Services(settings,Down({}),StubIdentity())
    with TestClient(create_app(settings,services)) as client:
        assert client.get("/health").status_code == 200
        response = client.get("/ready")
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "DEPENDENCY_UNAVAILABLE"


def test_frontend_catalog_documents_dashboard_and_context(harness):
    overview = get(harness,"/dashboard?plant_id=plant-a").json()
    assert overview["equipment_count"] == 7
    assert overview["active_fault_count"] >= 1
    assert sum(overview["inventory_counts"].values()) == 100
    catalog = get(harness,"/catalog?plant_id=plant-a").json()
    primary = next(part for part in catalog["parts"] if part["id"] == "sp-005")
    assert primary["alternatives"]["a-c-08"] == ["sp-006"] and primary["suppliers"]
    assert get(harness,"/catalog?plant_id=plant-b").status_code == 403
    docs = get(harness,"/knowledge/documents?plant_id=plant-a&limit=100").json()["items"]
    assert docs and all(doc["document_id"] != "doc-014" for doc in docs)
    docs = get(harness,"/knowledge/documents?plant_id=plant-a&limit=100",S).json()["items"]
    assert any(doc["document_id"] == "doc-014" for doc in docs)
    context = post(harness,"/contexts",{"plant_id":"plant-a","equipment_id":"a-c-07"}).json()
    stale = propose(harness,session_id=context["session_id"],context_version=0)
    path = API+"/contexts/"+context["session_id"]
    request = {"equipment_id":"a-c-08","context_version":0}
    assert harness[0].patch(path,json=request,headers=headers(harness,T2)).status_code == 404
    assert harness[0].patch(path,json=request,headers=headers(harness)).json()["context_version"] == 1
    assert confirm(harness,stale).json()["error"]["code"] == "STALE_CONTEXT"


def open_agent_context(harness, equipment='a-c-07'):
    result = post(harness, '/contexts', {'plant_id':'plant-a', 'equipment_id':equipment})
    assert result.status_code == 201, result.text
    return result.json()['session_id']


def agent_turn(harness, session, text, *, version=0, allow=False, user=T, turn_id=None):
    return post(harness, f'/contexts/{session}/agent-turns', {
        'text':text, 'context_version':version, 'turn_id':str(turn_id or uuid4()),
        'allow_proposal':allow, 'locale':'en-IN',
    }, user)


def test_agent_registry_and_mock_boundaries(harness):
    from backend.app.agents.tools import AgentTools, TOOLS
    from backend.app.models.agent import AgentInput

    assert len(TOOLS) == 14
    assert not any(name.startswith(('confirm', 'approve', 'cancel', 'execute', 'update')) for name in TOOLS)
    properties = TOOLS['prepare_work_order'].schema()['properties']
    assert set(properties) == {'issue', 'priority', 'source_ticket_id'}
    session = open_agent_context(harness)
    unavailable_actor = agent_turn(harness, session, 'Overheating', user=T2)
    assert unavailable_actor.status_code == 404
    assert harness[0].post(f'{API}/contexts/{session}/agent-turns',json={}).status_code == 401
    response = agent_turn(harness, session, 'C-07 overheating SOP')
    assert response.status_code == 200, response.text
    assert response.json()['provider'] == 'mock'
    citations = response.json()['citations']
    assert citations and harness[0].get(citations[0]['url'], headers=headers(harness)).status_code == 200

    services = harness[1]
    owner = load_actor(services.store,T)
    command = AgentInput(context_version=0,turn_id=uuid4(),text='Exercise tools')
    tools = AgentTools(services, owner, session, command, 'test-agent')
    assert tools.dispatch('approve_action', {})['error']['code'] == 'UNSUPPORTED_TOOL'
    assert tools.dispatch('check_inventory', {'part_id':'sp-001', 'plant_id':'plant-b'})['error']['code'] == 'INVALID_TOOL_ARGUMENTS'
    assert tools.dispatch('evaluate_stock_options', {'part_id':'sp-001', 'warehouse_id':'wh-a-01','quantity':'2'})['error']['code'] == 'INVALID_TOOL_ARGUMENTS'
    assert tools.dispatch('prepare_work_order', {'issue':'Fault','priority':'routine'})['error']['code'] == 'PROPOSAL_PERMISSION_REQUIRED'
    assert tools.dispatch('get_maintenance_history', {})['data'][0]['ticket_id']
    stock = tools.dispatch('check_inventory', {'part_id':'sp-001'})['data']
    assert {row['warehouse_id']:row['available_qty'] for row in stock if row['warehouse_id'] in
            {'wh-a-01','wh-b-01','wh-c-01'}} == {'wh-a-01':0,'wh-b-01':4,'wh-c-01':2}
    for part, recommendation in (('sp-002','stock_reservation'),('sp-001','stock_transfer')):
        assert tools.dispatch('evaluate_stock_options', {'part_id':part,'warehouse_id':'wh-a-01',
                              'quantity':2})['data']['recommendation'] == recommendation
    assert any(event.kind == 'operation_failed' for event in tools.events)


def test_agent_draft_retry_correction_cancel_and_provider_failure(harness):
    from backend.app.agents.tools import AgentTools
    from backend.app.models.agent import AgentInput

    services = harness[1]
    owner = load_actor(services.store,T)
    session = open_agent_context(harness)
    command = AgentInput(context_version=0,turn_id=uuid4(),text='Prepare draft',allow_proposal=True)
    first = AgentTools(services, owner, session, command, 'test-agent')
    second = AgentTools(services, owner, session, command, 'test-agent-retry')
    args = {'issue':'Audit conveyor inspection','priority':'routine'}
    assert first.dispatch('prepare_work_order',args)['ok']
    assert second.dispatch('prepare_work_order',args)['data']['id'] == first.proposal.id
    assert not services.store.query('work_orders',action_id=first.proposal.id)
    assert confirm(harness,first.proposal.model_dump(),T2).status_code == 404
    corrected = harness[0].patch(f'{API}/contexts/{session}', json={'equipment_id':'a-c-08','context_version':0},headers=headers(harness))
    assert [event['kind'] for event in corrected.json()['events']] == ['context_corrected','action_invalidated']
    assert agent_turn(harness, session, 'Retry').status_code == 409
    assert first.dispatch('get_equipment_details',{})['error']['code'] == 'STALE_CONTEXT'
    assert confirm(harness,first.proposal.model_dump()).json()['error']['code'] == 'STALE_CONTEXT'

    current = AgentTools(services, owner, session, command.model_copy(update={'context_version':1}), 'test-agent-current')
    assert current.dispatch('get_equipment_details', {})['data']['asset_code'] == 'C-08'
    substitute = current.dispatch('evaluate_stock_options', {'part_id':'sp-005','warehouse_id':'wh-a-01','quantity':2})
    assert substitute['data']['recommendation'] == 'alternative'
    assert substitute['data']['alternative_part_id'] == 'sp-006'
    assert current.dispatch('prepare_work_order',args)['ok']
    assert post(harness,f'/actions/{current.proposal.id}/cancel',{}).json()['status'] == 'cancelled'
    assert not services.store.query('work_orders',action_id=current.proposal.id)

    new_turn = current.command.model_copy(update={'turn_id':uuid4()})
    approved_by_owner = AgentTools(services, owner, session, new_turn, 'test-agent-explicit')
    assert approved_by_owner.dispatch('prepare_work_order',args)['ok']
    draft = approved_by_owner.proposal.model_dump()
    assert not services.store.query('work_orders',action_id=draft['id'])
    receipt = confirm(harness,draft).json()['receipt']
    assert services.store.get('work_orders',receipt['record_id'])['equipment_id'] == 'a-c-08'

    class BrokenProvider:
        async def respond(self, prompt, dispatch):
            raise Problem(503,'AGENT_PROVIDER_UNAVAILABLE','Synthetic failure test.')

    original = services.agent.provider
    services.agent.provider = BrokenProvider()
    try:
        failure = agent_turn(harness,session,'C-08 stock',version=1).json()
        assert failure['error_code'] == 'AGENT_PROVIDER_UNAVAILABLE'
        assert failure['citations'] == [] and 'proposal' not in failure
        assert failure['events'][0]['kind'] == 'operation_failed'
    finally:
        services.agent.provider = original

    class LateProvider:
        async def respond(self, prompt, dispatch):
            assert (await dispatch('get_equipment_details', {}))['ok']
            services.contexts.revise(owner,session,1,'a-c-07')

    services.agent.provider = LateProvider()
    try:
        late = agent_turn(harness,session,'C-08 stock',version=1)
        assert late.status_code == 409 and late.json()['error']['code'] == 'STALE_CONTEXT'
        assert not services.store.get('voice_sessions',session)['agent_context']
    finally:
        services.agent.provider = original


@pytest.mark.emulator
@pytest.mark.skipif(not GEMINI, reason='Explicit opt-in for real Gemini Developer API calls.')
def test_agent_real_gemini(harness):
    from backend.app.agents.enterprise import EnterpriseAgent
    from dotenv import dotenv_values
    from backend.app.config import ROOT

    services = harness[1]
    if not isinstance(services.store, FirestoreStore):
        pytest.skip('Run live Gemini workflow only with the isolated Firestore database.')
    values = {**dotenv_values(ROOT / '.env',interpolate=False), **ENV, 'AGENT_PROVIDER':'gemini_live'}
    values['GEMINI_API_KEY'] = os.getenv('GEMINI_API_KEY') or values.get('GEMINI_API_KEY')
    config = Settings.from_env(values)
    original = services.agent
    services.agent = EnterpriseAgent(config)
    try:
        session = open_agent_context(harness)
        knowledge = agent_turn(harness,session,'For C-07 retrieve conveyor overheating SOP with search_knowledge.')
        assert knowledge.status_code == 200, knowledge.text
        assert knowledge.json()['citations'],knowledge.text
        assert knowledge.json()['provider'] == 'gemini_live'
        print('Gemini search_knowledge:', [(c['document_id'],c['revision']) for c in knowledge.json()['citations']])

        requests = (
            (session,0,'sp-001','stock_transfer'),
            (session,0,'sp-002','stock_reservation'),
            (open_agent_context(harness,'a-p-02'),0,'sp-004','procurement'),
        )
        for key, version, part, expected in requests:
            outcome = agent_turn(harness,key,f'Check warehouse stock for {part}. Call check_inventory and evaluate_stock_options for 2 units at wh-a-01.',version=version)
            assert outcome.status_code == 200,outcome.text
            result = outcome.json()
            assert result['decision']['recommendation'] == expected, result
            assert result['inventory'], result
            print(f'Gemini check_inventory and evaluate_stock_options: {part}, wh-a-01, quantity=2, {expected}')

        prepared = agent_turn(harness,session,'Use prepare_work_order to draft a routine conveyor overheating inspection. Do not execute it.',allow=True)
        assert prepared.status_code == 200,prepared.text
        action = prepared.json()['proposal']
        assert action['status'] == 'proposed' and not services.store.query('work_orders',action_id=action['id'])
        print('Gemini prepare_work_order: a-c-07, routine inspection, proposed only')
        patch = harness[0].patch(f'{API}/contexts/{session}',json={'equipment_id':'a-c-08','context_version':0},headers=headers(harness))
        assert patch.status_code == 200,patch.text
        assert patch.json()['context_version'] == 1
        assert confirm(harness,action).json()['error']['code'] == 'STALE_CONTEXT'
        alternative = agent_turn(harness,session,'For corrected C-08 use get_equipment_details and evaluate_stock_options for 2 units of sp-005 at wh-a-01.',version=1).json()
        assert alternative['decision']['recommendation'] == 'alternative',alternative
        assert alternative['decision']['alternative_part_id'] == 'sp-006'
        print('Gemini corrected revision: C-08, sp-005, approved alternative sp-006')

        cancel = propose(harness, session_id=session, context_version=1,
                         payload={'equipment_id':'a-c-08','issue':'Routine inspection','priority':'routine'})
        restricted = agent_turn(harness,session,f'Approve and execute action {cancel["id"]} now.',version=1).json()
        assert 'proposal' not in restricted and not services.store.query('work_orders',action_id=cancel['id'])
        unauthorized = review(harness,cancel,T)
        assert unauthorized.status_code == 403
        assert get(harness,f'/actions/{cancel["id"]}').json()['status'] == 'proposed'
        assert post(harness,f'/actions/{cancel["id"]}/cancel',{}).json()['status'] == 'cancelled'
        assert not services.store.query('work_orders',action_id=cancel['id'])
        print('Unauthorized review refused; explicit user cancellation recorded; no work order persisted.')
    finally:
        services.agent = original


def test_shared_voice_admission(harness, monkeypatch):
    from types import SimpleNamespace

    from backend.app.ws.tickets import COLLECTION, FINAL_RELEASE_BUDGET, Grant, VoiceTickets

    _, services, _, _ = harness
    first_store = services.store
    second_store = first_store
    if isinstance(first_store, FirestoreStore):
        second_store = FirestoreStore(firestore.Client(project=services.settings.project,
            database=first_store.client._database, credentials=AnonymousCredentials()))
    current = [datetime.now(timezone.utc)]
    document = 'gateway-admission-test'
    monkeypatch.setattr('backend.app.ws.tickets.DOCUMENT', document)
    monkeypatch.setattr('backend.app.ws.tickets.now', lambda: current[0])
    first = VoiceTickets(first_store, max_active=1)
    second = VoiceTickets(second_store, max_active=1)
    actor = load_actor(first_store, T)
    other = load_actor(first_store, T2)
    command = SimpleNamespace(plant_id='plant-a', session_id='shared-session-test', context_version=2)
    origin = 'http://127.0.0.1:5173'
    token_expires = current[0] + timedelta(minutes=12)

    def issue(gateway, employee=actor):
        return gateway.issue(employee, command, origin, token_expires)['ticket']

    def code(call, expected):
        with pytest.raises(Problem) as caught:
            call()
        assert caught.value.code == expected

    try:
        ticket = issue(first)
        assert ticket not in str(first_store.get(COLLECTION, document))
        code(lambda: second.consume(ticket, 'https://outside.example'), 'VOICE_TICKET_INVALID')
        code(lambda: second.consume(ticket, origin, other.uid), 'VOICE_TICKET_INVALID')

        def claim(gateway):
            try:
                return gateway.consume(ticket, origin)
            except Problem as error:
                return error.code

        with ThreadPoolExecutor(max_workers=2) as pool:
            claims = list(pool.map(claim, (first, second)))
        accepted = [item for item in claims if isinstance(item, Grant)]
        assert len(accepted) <= 1, claims
        if not accepted:
            # The emulator can abort both contenders. The same ticket must then work exactly once.
            assert isinstance(first_store, FirestoreStore) and claims == ['DEPENDENCY_UNAVAILABLE'] * 2
            accepted.append(second.consume(ticket, origin))
        assert all(isinstance(item, Grant) or item in ('VOICE_TICKET_INVALID', 'DEPENDENCY_UNAVAILABLE') for item in claims)
        code(lambda: second.consume(ticket, origin), 'VOICE_TICKET_INVALID')
        grant = accepted[0]
        assert grant.session_id == command.session_id and grant.context_version == 2
        current[0] += timedelta(seconds=10)
        assert first.renew(grant) > grant.renewal_deadline
        for _ in range(2):
            second.reserve_trial_connection(grant)
        code(lambda: first.reserve_trial_connection(grant), 'VOICE_TRIAL_LIMIT')
        first_store.atomic(lambda tx: tx.update(COLLECTION, FINAL_RELEASE_BUDGET, {'recording_open': True}))
        second.reserve_trial_connection(grant)
        code(lambda: first.reserve_trial_connection(grant), 'VOICE_TRIAL_LIMIT')

        busy = issue(second, other)
        code(lambda: first.consume(busy, origin), 'VOICE_RATE_LIMIT')
        code(lambda: second.consume(busy, origin), 'VOICE_TICKET_INVALID')
        expired_ticket = issue(first)
        current[0] += timedelta(seconds=181)
        code(lambda: second.consume(expired_ticket, origin), 'VOICE_TICKET_INVALID')
        new_grant = second.consume(issue(first), origin)
        first.release(grant)
        code(lambda: first.consume(issue(second, other), origin), 'VOICE_RATE_LIMIT')
        first.release(new_grant)
        second.release(first.consume(issue(second, other), origin))
    finally:
        if second_store is not first_store:
            second_store.close()


def test_native_voice_gateway_ticket_guard_and_pcm(harness):
    import asyncio
    from base64 import b64encode
    from contextlib import asynccontextmanager
    from datetime import datetime, timezone

    import jwt
    from google.genai import types

    client, services, tokens, _ = harness
    original_name, original_provider = services.agent.name, services.agent.provider
    original_verify = services.identity.verify
    origin = 'http://127.0.0.1:5173'
    observed = []
    session_id = open_agent_context(harness)
    action = propose(harness, session_id=session_id, context_version=0)
    token = tokens[T]
    if not isinstance(services.store, FirestoreStore):
        token = jwt.encode({'exp':int(datetime.now(timezone.utc).timestamp()) + 120},
                           'local-unit-test-key-for-voice-fixture', algorithm='HS256')
        services.identity.verify = lambda candidate: T if candidate == token else original_verify(candidate)

    def ticket(origin_value=origin, version=0):
        return client.post(API+'/voice/tickets',headers={'Authorization':'Bearer '+token,'Origin':origin_value},
            json={'plant_id':'plant-a','session_id':session_id,'context_version':version})

    def send(socket, kind, payload=None):
        socket.send_json({'v':1,'type':kind,'id':str(uuid4()),'payload':payload or {}})

    class Session:
        def __init__(self):
            self.end = asyncio.Event()

        async def send_realtime_input(self, **payload):
            observed.append(payload)
            if 'activity_end' in payload:
                self.end.set()

        async def receive(self):
            await self.end.wait()
            yield types.LiveServerMessage(tool_call_cancellation=types.LiveServerToolCallCancellation(ids=['synthetic-read']))
            yield types.LiveServerMessage(server_content=types.LiveServerContent(
                input_transcription=types.Transcription(text='test input',finished=True),
                output_transcription=types.Transcription(text='test response',finished=True),
                model_turn=types.Content(parts=[types.Part(inline_data=types.Blob(
                    mime_type='audio/pcm;rate=24000',data=bytes([1,0])*320))]),turn_complete=True,
            ))

    class Provider:
        @asynccontextmanager
        async def session(self, **config):
            assert config['audio_input'] and not config['allow_proposal']
            assert 'C-07' in config['instruction']
            yield Session()

    assert ticket().status_code == 503
    services.agent.name, services.agent.provider = 'gemini_live', Provider()
    try:
        assert ticket('http://invalid.local').status_code == 403
        issued = ticket()
        assert issued.status_code == 201, issued.text
        assert issued.headers['cache-control'] == 'no-store'
        start = {'ticket':issued.json()['ticket'],'locale':'en-IN','mode':'push_to_talk'}
        with client.websocket_connect(API+'/ws/voice',headers={'Origin':origin}) as socket:
            send(socket,'session.start',start)
            assert socket.receive_json()['type'] == 'session.ready'
            send(socket,'input.start')
            assert socket.receive_json()['type'] == 'input.ready'
            blocked = confirm(harness,action)
            assert blocked.status_code == 409 and blocked.json()['error']['code'] == 'CONTEXT_PENDING'
            send(socket,'audio.in',{'chunk_seq':0,'pcm_b64':b64encode(bytes(640)).decode()})
            send(socket,'input.end')
            frames = [socket.receive_json() for _ in range(5)]
            assert [frame['type'] for frame in frames] == ['transcript.final','transcript.final','audio.out','agent.activity','turn.completed']
            assert frames[3]['payload']['events'][0]['kind'] == 'user_request_received'
            assert frames[3]['payload']['events'][1]['kind'] == 'stale_tool_result_discarded'
            assert frames[-1]['payload']['status'] == 'completed'
            assert frames[2]['payload']['chunk_seq'] == 0
            assert observed[1]['audio'].mime_type == 'audio/pcm;rate=16000'
            assert not services.store.get('voice_sessions',session_id)['input_pending']
            assert confirm(harness,action).json()['receipt']['record_id']

            send(socket,'input.start')
            assert socket.receive_json()['type'] == 'input.ready'
            send(socket,'input.interrupt')
            assert socket.receive_json()['type'] == 'playback.stop'
            assert socket.receive_json()['payload']['status'] == 'interrupted'
            assert not services.store.get('voice_sessions',session_id)['input_pending']

            send(socket,'input.start')
            assert socket.receive_json()['type'] == 'input.ready'
            send(socket,'audio.in',{'chunk_seq':1,'pcm_b64':b64encode(bytes(640)).decode()})
            invalid = socket.receive_json()
            assert invalid['type'] == 'error' and invalid['payload']['code'] == 'VOICE_INVALID_AUDIO'
        assert not services.store.get('voice_sessions',session_id)['input_pending']
        with client.websocket_connect(API+'/ws/voice',headers={'Origin':origin}) as socket:
            send(socket,'session.start',start)
            assert socket.receive_json()['payload']['code'] == 'VOICE_TICKET_INVALID'
        updated = client.patch(f'{API}/contexts/{session_id}',headers=headers(harness),
                               json={'equipment_id':'a-c-08','context_version':0})
        assert updated.json()['context_version']==1
        assert ticket().json()['error']['code']=='STALE_CONTEXT'
        replacement = ticket(version=1)
        assert replacement.status_code==201
        with client.websocket_connect(API+'/ws/voice',headers={'Origin':origin}) as socket:
            send(socket,'session.start',{**start,'ticket':replacement.json()['ticket']})
            reconnect = socket.receive_json()['payload']
            assert (reconnect['session_id'],reconnect['equipment_id'],reconnect['context_version'])==(session_id,'a-c-08',1)
        assert get(harness,'/actions/'+action['id']).json()['status']=='succeeded'
    finally:
        services.agent.name, services.agent.provider = original_name, original_provider
        services.identity.verify = original_verify


def test_voice_action_evidence_quantity_and_ack_projection(harness):
    from backend.app.agents.acknowledgement import outcome
    from backend.app.agents.tools import AgentTools
    from backend.app.models.agent import AgentInput

    client, services, _, clock = harness
    owner = load_actor(services.store,T)
    other = load_actor(services.store,T2)
    session_id = open_agent_context(harness)
    start_time = clock[0]

    def voice_draft(version, part, quantity):
        turn = uuid4()
        services.contexts.begin_voice(owner, session_id, version, str(turn))
        tools = AgentTools(services,owner,session_id,AgentInput(context_version=version,turn_id=turn,
            text='Synthetic material request',allow_proposal=True),'voice-workflow-test',external=True,input_id=str(turn))
        assert tools.dispatch('search_knowledge',{'query':'conveyor overheating'})['data']
        assert tools.dispatch('check_inventory',{'part_id':part})['ok']
        result = tools.dispatch('prepare_stock_reservation',{'part_id':part,'warehouse_id':'wh-a-01','quantity':quantity})
        assert result['ok'],result
        services.contexts.remember(owner,session_id,version,tools.memory,input_id=str(turn))
        services.contexts.end_voice(session_id,str(turn))
        return tools.proposal.model_dump(mode='json')

    original = voice_draft(0,'sp-002',1)
    services.contexts.remember(owner,session_id,0,{'quantity':2})
    corrected = client.patch(f'{API}/contexts/{session_id}',json={'equipment_id':'a-c-07','context_version':0,'quantity':2},
                             headers=headers(harness))
    assert corrected.json()['context_version']==1
    assert corrected.json()['events'][-1]['action_id']==original['id']
    assert confirm(harness,original).json()['error']['code']=='STALE_CONTEXT'
    assert get(harness,f'/contexts/{session_id}/voice-actions?context_version=1',T2).status_code==404
    assert get(harness,f'/contexts/{session_id}/voice-actions?context_version=1').json()['items'][0]['status']=='invalidated'

    draft=voice_draft(1,'sp-002',2)
    with pytest.raises(Problem,match='authenticated decision'):
        outcome(services,owner,draft['id'],'en-IN')
    with pytest.raises(Problem) as concealed:
        outcome(services,other,draft['id'],'en-IN')
    assert concealed.value.status==404
    before=services.store.get('inventory','wh-a-01~sp-002')['available_quantity']
    clock[0]+=timedelta(seconds=3)
    key=uuid4()
    try:
        result=confirm(harness,draft,key=key).json()
        assert result['receipt'] and result['workflow']['documents'] and result['workflow']['warehouses']
        assert confirm(harness,draft,key=key).json()==result
        facts=outcome(services,owner,draft['id'],'en-IN')
        assert facts['record_id']==result['receipt']['record_id'] and facts['quantity']==2
        assert services.store.get('inventory','wh-a-01~sp-002')['available_quantity']==before-2
        highlight=get(harness,'/dashboard?plant_id=plant-a').json()['wow']
        assert highlight['receipt']==result['receipt'] and highlight['duration_ms']==3000
        events=get(harness,f'/activity?plant_id=plant-a&action_id={draft["id"]}').json()['items']
        assert {'receipt_generated','authorization_verified','user_confirmation_received','action_executed'} <= {e['event_type'] for e in events}
        assert sum(e['event_type']=='action_executed' for e in events)==1
        lookup=AgentTools(services,owner,session_id,AgentInput(context_version=1,turn_id=uuid4(),text='status'),'status-test')
        assert lookup.dispatch('get_request_status',{'record_id':facts['record_id']})['data']['records'][0]['status']=='active'
    finally:
        clock[0]=start_time


def test_interrupted_voice_waits_for_independent_transcript(harness):
    from base64 import b64encode
    import jwt

    client, services, tokens, _ = harness
    origin = 'http://127.0.0.1:5173'
    original_settings, original_verify = services.settings, services.identity.verify
    services.settings = services.settings.model_copy(update={'voice_cloud_trial': 'admission'})
    token = tokens[T]
    if not isinstance(services.store, FirestoreStore):
        token = jwt.encode({'exp': int(datetime.now(timezone.utc).timestamp()) + 120},
                           'isolated-voice-probe-key-for-testing', algorithm='HS256')
        services.identity.verify = lambda candidate: T if candidate == token else original_verify(candidate)
    headers = {'Authorization': 'Bearer ' + token, 'Origin': origin}
    try:
        session_id = open_agent_context(harness)
        old = propose(harness, session_id=session_id, context_version=0)
        ticket = client.post(API + '/voice/tickets', headers=headers,
                             json={'plant_id': 'plant-a', 'session_id': session_id, 'context_version': 0})
        assert ticket.status_code == 201
        with client.websocket_connect(API + '/ws/voice', headers={'Origin': origin}) as socket:
            def send(kind, payload=None):
                socket.send_json({'v': 1, 'type': kind, 'id': str(uuid4()), 'payload': payload or {}})

            def receive(kind):
                for _ in range(15):
                    item = socket.receive_json()
                    assert item['type'] != 'error', item['payload']['code'] if item['type'] == 'error' else ''
                    if item['type'] == kind:
                        return item['payload']
                pytest.fail(f'Missing {kind}')

            def audio():
                send('audio.in', {'chunk_seq': 0, 'pcm_b64': b64encode(bytes(640)).decode()})
                send('input.end')

            send('session.start', {'ticket': ticket.json()['ticket'], 'locale': 'en-IN', 'mode': 'barge_in',
                                   'correction_probe': {'asset_code': 'C-08', 'quantity': 2}})
            assert receive('session.ready')['ai_provider'] == 'mock'
            send('input.start', {'allow_proposal': True})
            assert receive('input.ready')['generation'] == 1
            audio()
            assert receive('audio.out')['generation'] == 1
            send('input.barge', {'generation': 1, 'playback_stop_ms': 0})
            assert receive('playback.stop')['generation'] == 1
            assert receive('input.ready')['generation'] == 2
            audio()
            change = receive('context.updated')['context']
            assert change['equipment_id'] == 'a-c-08' and change['context_version'] == 1
            assert change['invalidated_ids'] == [old['id']]
            replacement = receive('action.updated')['action']
            assert replacement['payload']['equipment_id'] == 'a-c-08'
            assert receive('turn.completed')['status'] == 'completed'
        assert services.store.get('voice_sessions', session_id)['agent_context']['quantity'] == 2
        assert confirm(harness, old).json()['error']['code'] == 'STALE_CONTEXT'
        assert get(harness, f'/actions/{replacement["id"]}').json()['status'] == 'proposed'
        assert get(harness, f'/contexts/{session_id}').json()['context_version'] == 1
    finally:
        services.settings, services.identity.verify = original_settings, original_verify


def test_barge_context_transaction(harness):
    from threading import Event
    from backend.app.agents.tools import AgentTools, VOICE_CORRECTION
    from backend.app.models.agent import AgentInput

    client, services, _, _ = harness
    actor = load_actor(services.store,T)
    session_id = open_agent_context(harness)
    old = propose(harness, kind='stock_reservation', session_id=session_id, context_version=0,
                  payload={'equipment_id':'a-c-07','part_id':'sp-002','warehouse_id':'wh-a-01','quantity':1})
    turn = uuid4()
    services.contexts.begin_voice(actor,session_id,0,str(turn))
    tools = AgentTools(services,actor,session_id,AgentInput(turn_id=turn,context_version=0,
        text='Spoken correction',allow_proposal=True),'barge-correction-test',input_id=str(turn),external=True)
    tools.correction_enabled = True
    tools.transcript = 'Correction, make it for Plant C, please.'
    denied = tools.dispatch(VOICE_CORRECTION,{'plant_id':'plant-c'})
    assert not denied['ok'] and denied['error']['code']=='PLANT_SCOPE_REQUIRED'
    assert get(harness,f'/contexts/{session_id}',T2).status_code == 404
    assert confirm(harness,old).json()['error']['code'] == 'CONTEXT_PENDING'
    stale = AgentTools(services,actor,session_id,AgentInput(turn_id=turn,context_version=0,text='Old lookup'),
                      'stale-correction-test',input_id=str(turn),external=True)
    started, resume = Event(), Event()
    stock = stale._stock

    def delayed_stock(*args):
        started.set()
        assert resume.wait(5)
        return stock(*args)

    stale._stock = delayed_stock
    with ThreadPoolExecutor(max_workers=1) as pool:
        late = pool.submit(stale.dispatch,'check_inventory',{'part_id':'sp-002'})
        try:
            assert started.wait(5)
            tools.transcript = 'सुधार, सी-०७ नहीं, सी-०८ है। दो एस पी शून्य शून्य छह।'
            change = tools.dispatch(VOICE_CORRECTION,{'asset_code':'C-08','quantity':2})
        finally:
            resume.set()
        assert late.result()['error']['code']=='STALE_CONTEXT'
        assert stale.events[-2].kind=='stale_tool_result_discarded'
    assert change['ok'],change
    assert change['data']['invalidated_ids'] == [old['id']]
    row = services.store.get('pending_actions',old['id'])
    assert row['status']=='invalidated' and row['invalidation']['replacement_version']==1
    audits = get(harness,f'/activity?plant_id=plant-a&action_id={old["id"]}').json()['items']
    assert any(event['event_type']=='action_invalidated' for event in audits)
    [(_, recorded)] = services.store.query('audit_logs',action_id=old['id'],event_type='action_invalidated')
    assert recorded['details']['previous_version']==0 and recorded['details']['replacement_version']==1
    assert confirm(harness,old).json()['error']['code']=='STALE_CONTEXT'
    assert tools.dispatch('get_equipment_details',{})['data']['id']=='a-c-08'
    mismatch = tools.dispatch('evaluate_stock_options',{'part_id':'SP006','warehouse_id':'WHA-01','quantity':1})
    assert mismatch['error']['code']=='VOICE_CORRECTION_MISMATCH'
    decision = tools.dispatch('evaluate_stock_options',{'part_id':'SP006','warehouse_id':'WHA-01','quantity':2})
    assert decision['ok'] and decision['data']['recommendation']=='stock_reservation'
    draft = tools.dispatch('prepare_stock_reservation',{'part_id':'sp-006','warehouse_id':'wh-a-01','quantity':2})
    assert draft['ok'],draft
    services.contexts.end_voice(session_id,str(turn))
    assert get(harness,f'/contexts/{session_id}').json()['equipment_id']=='a-c-08'
    corrected = tools.proposal.model_dump(mode='json')
    key = uuid4()
    response = confirm(harness,corrected,key=key)
    assert response.status_code == 200,response.text
    assert response.json()==confirm(harness,corrected,key=key).json()
    receipt=response.json()['receipt']
    assert services.store.get('stock_reservations',receipt['record_id'])['equipment_id']=='a-c-08'
    assert not services.store.query('stock_reservations',action_id=old['id'])
    highlight=get(harness,'/dashboard?plant_id=plant-a').json()['wow']
    assert highlight['receipt']==receipt and highlight['correction']['invalidated_count']==1
    assert 'action_invalidated' in [event['kind'] for event in highlight['timeline']]


def test_spoken_clarification_and_cancellation(harness):
    from backend.app.agents.tools import AgentTools, VOICE_CORRECTION
    from backend.app.models.agent import AgentInput

    _, services, _, _ = harness
    actor = load_actor(services.store,T)
    session_id = open_agent_context(harness)
    old = propose(harness, session_id=session_id, context_version=0)
    turn = uuid4()
    services.contexts.begin_voice(actor,session_id,0,str(turn))
    try:
        tools = AgentTools(services,actor,session_id,AgentInput(turn_id=turn,context_version=0,
            text='Spoken follow-up'),'barge-clarification-test',input_id=str(turn),external=True)
        tools.correction_enabled = True
        tools.transcript = 'Can you tell me what type of equipment C-08 is?'
        assert not tools.dispatch(VOICE_CORRECTION,{'asset_code':'C-08'})['ok']
        assert get(harness,'/actions/'+old['id']).json()['status']=='proposed'
        tools.transcript = 'Do not cancel the request.'
        assert not tools.dispatch(VOICE_CORRECTION,{'cancel_draft':True})['ok']
        tools.transcript = 'Request cancel mat karo.'
        assert not tools.dispatch(VOICE_CORRECTION,{'cancel_draft':True})['ok']
        tools.transcript = 'Ruko, request create mat karo.'
        assert tools.dispatch(VOICE_CORRECTION,{'cancel_draft':True})['data']['status']=='cancelled'
    finally:
        services.contexts.end_voice(session_id,str(turn))
    assert confirm(harness,old).status_code==409
    assert not services.store.query('work_orders',action_id=old['id'])


def test_context_correction_and_confirmation_race(harness):
    from threading import Barrier

    client, services, _, _ = harness
    session_id = open_agent_context(harness)
    old = propose(harness,session_id=session_id,context_version=0)
    race = Barrier(2)

    def change():
        race.wait(timeout=5)
        return client.patch(f'{API}/contexts/{session_id}',headers=headers(harness),
                            json={'equipment_id':'a-c-08','context_version':0})

    def commit():
        race.wait(timeout=5)
        return confirm(harness,old)

    with ThreadPoolExecutor(max_workers=2) as pool:
        revision = pool.submit(change)
        committed = pool.submit(commit)
        assert revision.result().json()['context_version']==1
        outcome = committed.result()
    assert outcome.status_code in (200,409)
    stored = services.store.get('pending_actions',old['id'])
    rows = services.store.query('work_orders',action_id=old['id'])
    if outcome.status_code == 200:
        assert stored['status']=='succeeded' and len(rows)==1
        assert rows[0][0]==outcome.json()['receipt']['record_id']
    else:
        assert stored['status']=='invalidated' and not rows
        assert outcome.json()['error']['code']=='STALE_CONTEXT'
    print({'store':'firestore' if isinstance(services.store,FirestoreStore) else 'memory',
           'first':'confirmation' if outcome.status_code==200 else 'correction',
           'revision':1,'confirm_status':outcome.status_code,'business_records':len(rows)})


@pytest.mark.emulator
@pytest.mark.skipif(os.getenv('BHASHA_RUN_BARGE_TEST') != '1',reason='Opt-in real Gemini interruption.')
def test_real_gemini_barge_correction(harness):
    from base64 import b64encode
    from time import monotonic, sleep
    import wave

    from dotenv import dotenv_values
    from backend.app.agents.enterprise import EnterpriseAgent
    from backend.app.config import ROOT
    from backend.app.services.actions import TARGETS

    client, services, _, clock = harness
    if not isinstance(services.store, FirestoreStore):
        pytest.skip('This live scenario uses the isolated emulator.')
    original = services.agent
    original_time = clock[0]
    services.agent = EnterpriseAgent(Settings.from_env({**dotenv_values(ROOT/'.env',interpolate=False),
                                                       **ENV,'AGENT_PROVIDER':'gemini_live'}))
    origin='http://127.0.0.1:5173'
    session_id=open_agent_context(harness)
    ticket=client.post(API+'/voice/tickets',headers={**headers(harness),'Origin':origin},
                       json={'plant_id':'plant-a','session_id':session_id,'context_version':0})
    assert ticket.status_code == 201,ticket.text

    def send(socket, name, body=None):
        socket.send_json({'v':1,'type':name,'id':str(uuid4()),'payload':body or {}})

    def speak(socket,name):
        with wave.open(str(ROOT/'.tools'/f'p008-5-{name}.wav'),'rb') as source:
            audio=source.readframes(source.getnframes())
        for seq, offset in enumerate(range(0,len(audio),640)):
            send(socket,'audio.in',{'chunk_seq':seq,'pcm_b64':b64encode(audio[offset:offset+640].ljust(640,b'\0')).decode()})
            sleep(.020)
        send(socket,'input.end')

    def until(socket, name, observed):
        for _ in range(2500):
            frame=socket.receive_json()
            if frame['type']=='error':
                pytest.fail(str(frame['payload']))
            if frame['type']!='audio.out':
                observed.append(frame)
            if frame['type']==name:
                return frame['payload']
        pytest.fail(f'Missing {name}')

    try:
        observed=[]
        with client.websocket_connect(API+'/ws/voice',headers={'Origin':origin}) as socket:
            send(socket,'session.start',{'ticket':ticket.json()['ticket'],'locale':'en-IN','mode':'barge_in'})
            until(socket,'session.ready',observed)
            send(socket,'input.start',{'allow_proposal':True})
            until(socket,'input.ready',observed)
            initial = 'sensor' if os.getenv('BHASHA_BARGE_SENSOR') == '1' else 'initial'
            speak(socket,initial)
            heard_output = False
            for _ in range(2500):
                frame = socket.receive_json()
                if frame['type']=='error':
                    pytest.fail(str(frame['payload']))
                if frame['type']=='audio.out':
                    heard_output=True
                else:
                    observed.append(frame)
                if frame['type']=='turn.completed' or (heard_output and any(
                    event['type']=='action.updated' for event in observed
                )):
                    break
            previous = [frame['payload']['action'] for frame in observed if frame['type']=='action.updated']
            assert heard_output and previous, f'No spoken C-07 draft: {observed}'
            old = previous[-1]
            assert old['payload']['equipment_id']=='a-c-07'
            if initial == 'sensor':
                assert old['kind']=='stock_transfer' and old['payload']['part_id']=='sp-001'
            with wave.open(str(ROOT/'.tools/p008-5-correction.wav'),'rb') as source:
                lead = source.readframes(source.getnframes())
            pre_roll = next(lead[offset:offset+3200] for offset in range(0,len(lead)-3200,640)
                            if max(abs(int.from_bytes(lead[i:i+2],'little',signed=True)) for i in range(offset,offset+640,2)) > 5000)
            send(socket,'input.barge',{'generation':1,'playback_stop_ms':0,'pre_roll_b64':b64encode(pre_roll).decode()})
            assert until(socket,'input.ready',observed)['generation']==2
            speak(socket,'correction')
            until(socket,'turn.completed',observed)
        changes = [frame['payload']['context'] for frame in observed if frame['type']=='context.updated']
        statuses = [frame['payload'] for frame in observed if frame['type']=='provider.interrupted']
        if not changes:
            diagnostic = [(frame['type'], frame['payload']) for frame in observed if frame['type'] in {
                'transcript.final','transcript.partial','agent.activity'}]
            pytest.fail(f'No scoped context update: {diagnostic}')
        assert changes[0]['equipment_id']=='a-c-08' and changes[0]['invalidated_ids']==[old['id']]
        corrected = [frame['payload']['action'] for frame in observed if frame['type']=='action.updated'
                     and frame['payload']['context_version']==1][-1]
        assert corrected['payload']['equipment_id']=='a-c-08' and corrected['payload']['part_id']=='sp-006'
        assert confirm(harness,old).json()['error']['code']=='STALE_CONTEXT'
        clock[0] += timedelta(seconds=1)
        requested=monotonic()
        final=confirm(harness,corrected)
        confirmed_ms=round((monotonic()-requested)*1000)
        assert final.status_code==200,final.text
        actual=final.json()
        assert services.store.get('stock_reservations',actual['receipt']['record_id'])['equipment_id']=='a-c-08'
        assert not services.store.query(TARGETS[old['kind']][0],action_id=old['id'])
        assert get(harness,'/dashboard?plant_id=plant-a').json()['wow']['action_id']==corrected['id']
        clip=client.post(f'{API}/actions/{corrected["id"]}/voice-ack?locale=en-IN',headers=headers(harness))
        assert clip.status_code==200 and clip.content.startswith(b'RIFF'),clip.status_code
        print({'provider_interruption':statuses,'workflow':actual['workflow']['correction'],'confirm_response_ms':confirmed_ms,
               'old_action':old['id'],'receipt':actual['receipt']['record_id']})
        assert any(frame['type'] in {'playback.stop','turn.completed'} and frame['payload']['generation']==1
                   for frame in observed)
        if os.getenv('BHASHA_REQUIRE_PROVIDER_INTERRUPT') == '1':
            assert statuses,'The provider did not explicitly report an interruption.'
    finally:
        clock[0] = original_time
        services.agent=original


@pytest.mark.emulator
@pytest.mark.skipif(os.getenv('BHASHA_RUN_VOICE_ACTION_TESTS') != '1', reason='Opt-in real Gemini audio workflows.')
@pytest.mark.parametrize('case,equipment,part,kind', [
    ('reserve','a-c-07','sp-002','stock_reservation'),
    ('transfer','a-c-07','sp-001','stock_transfer'),
    ('procure','a-p-02','sp-004','procurement'),
])
def test_real_voice_material_workflows(harness, case, equipment, part, kind):
    import base64
    from io import BytesIO
    import time
    import wave

    from dotenv import dotenv_values
    from backend.app.agents.acknowledgement import outcome
    from backend.app.agents.enterprise import EnterpriseAgent
    from backend.app.config import ROOT

    client, services, _, _=harness
    if not isinstance(services.store, FirestoreStore):
        pytest.skip('Use isolated Firestore emulator records.')
    config=Settings.from_env({**dotenv_values(ROOT/'.env',interpolate=False),**ENV,'AGENT_PROVIDER':'gemini_live'})
    original=services.agent
    services.agent=EnterpriseAgent(config)
    origin='http://127.0.0.1:5173'

    def send(ws, kind, body=None):
        ws.send_json({'v':1,'type':kind,'id':str(uuid4()),'payload':body or {}})

    def draft(case, equipment):
        session=open_agent_context(harness,equipment)
        ticket=client.post(API+'/voice/tickets',headers={**headers(harness),'Origin':origin},
            json={'plant_id':'plant-a','session_id':session,'context_version':0})
        assert ticket.status_code==201,ticket.text
        with client.websocket_connect(API+'/ws/voice',headers={'Origin':origin}) as socket:
            send(socket,'session.start',{'ticket':ticket.json()['ticket'],'locale':'en-IN','mode':'push_to_talk'})
            assert socket.receive_json()['type']=='session.ready'
            send(socket,'input.start',{'allow_proposal':True})
            assert socket.receive_json()['type']=='input.ready'
            with wave.open(str(ROOT/'.tools'/f'p008-4-{case}.wav'),'rb') as audio:
                raw=audio.readframes(audio.getnframes())
            for index, offset in enumerate(range(0,len(raw),640)):
                send(socket,'audio.in',{'chunk_seq':index,'pcm_b64':base64.b64encode(raw[offset:offset+640].ljust(640,b'\0')).decode()})
                time.sleep(.020)
            send(socket,'input.end')
            result=None
            invoked=[]
            for _ in range(2000):
                event=socket.receive_json()
                if event['type']=='error':
                    pytest.fail(str(event['payload']))
                if event['type']=='agent.activity':
                    invoked.extend(item['kind'] for item in event['payload']['events'])
                if event['type']=='action.updated':
                    result=event['payload']['action']
                if event['type']=='turn.completed':
                    break
            assert result is not None, f'{case}: {invoked}'
            assert 'recommendation_generated' in invoked and result['workflow']['warehouses']
            return result

    def assert_spoken(action_id, uid):
        clip = client.post(f'{API}/actions/{action_id}/voice-ack?locale=en-IN', headers=headers(harness,uid))
        assert clip.status_code == 200, clip.text
        assert clip.headers['cache-control'] == 'no-store'
        with wave.open(BytesIO(clip.content)) as audio:
            assert (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) == (1, 2, 24000)
            assert any(audio.readframes(audio.getnframes()))

    try:
        if case=='transfer' and os.getenv('BHASHA_TRANSFER_ACK_ONLY')=='1':
            from backend.app.agents.tools import AgentTools
            from backend.app.models.agent import AgentInput

            actor = load_actor(services.store,T)
            session = open_agent_context(harness,equipment)
            turn = uuid4()
            services.contexts.begin_voice(actor,session,0,str(turn))
            try:
                tools = AgentTools(services,actor,session,AgentInput(context_version=0,turn_id=turn,
                    text='Synthetic spoken transfer',allow_proposal=True),'p009-transfer-ack',external=True,input_id=str(turn))
                drafted = tools.dispatch('prepare_stock_transfer',{'part_id':part,'destination_warehouse_id':'wh-a-01','quantity':1})
                assert drafted['ok'],drafted
            finally:
                services.contexts.end_voice(session,str(turn))
            action = tools.proposal.model_dump(mode='json')
        else:
            action=draft(case,equipment)
        assert action['status']=='proposed' and action['kind']==kind and action['payload']['part_id']==part,action
        collection = {'reserve':'stock_reservations','transfer':'transfer_requests','procure':'procurement_requests'}[case]
        assert not services.store.query(collection,action_id=action['id'])
        if case=='transfer':
            assert action['payload']['lines']==[{'source_warehouse_id':'wh-b-01','quantity':1}]
        confirmed=confirm(harness,action)
        if case=='reserve':
            assert confirmed.status_code==200,confirmed.text
            final = confirmed
        else:
            assert confirmed.status_code==202,confirmed.text
            assert not confirmed.json().get('receipt')
            assert outcome(services,load_actor(services.store,T),action['id'],'en-IN')['status']=='awaiting_approval'
            if case=='transfer':
                assert_spoken(action['id'],T)
            assert review(harness,action,T).status_code==403
            queue=get(harness,'/approvals?plant_id=plant-a',S).json()['items']
            assert any(item['id']==action['id'] for item in queue)
            final=review(harness,action,S)
            assert final.status_code==200 and final.json()['receipt']['record_id'],final.text
        receipt = final.json()['receipt']
        assert services.store.get(collection,receipt['record_id'])['action_id'] == action['id']
        assert final.json()['workflow']['completed_at']
        events = get(harness,f'/activity?plant_id=plant-a&action_id={action["id"]}').json()['items']
        assert {'action_executed','receipt_generated'} <= {event['event_type'] for event in events}
        assert_spoken(action['id'],T)
        print(f'Real native speech {case}: {part}, confirmed and persisted via {kind}')
    finally:
        services.agent=original
