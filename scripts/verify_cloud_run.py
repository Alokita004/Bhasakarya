"""Smoke-test the approved Cloud Run revision and its Firebase employee boundary."""
import argparse
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
from urllib.parse import urlsplit
from uuid import uuid4

import requests
import firebase_admin
from firebase_admin import auth, credentials as adc_credentials
from websockets.exceptions import InvalidStatus
from websockets.sync.client import connect

from dataset_common import DEFAULT_DATA, read_collection
from seed_cloud import DEMO_UIDS, PROJECT, guard
from verify_cloud import cloud_auth, credentials, require, sign_in

REGION = "asia-south1"
SERVICE = "bhashakarya-api"
API = "/api/v1"
ORIGIN = "https://bhashakarya-hackathon.web.app"


def gcloud(*args):
    cli = shutil.which("gcloud.cmd")
    if not cli:
        cli = str(Path(os.environ["LOCALAPPDATA"]) / "Google/Cloud SDK/google-cloud-sdk/bin/gcloud.cmd")
    result = subprocess.run([cli, *args], text=True, capture_output=True, timeout=35)
    require(result.returncode == 0, "Google Cloud CLI lookup or authentication failed.")
    return result.stdout.strip()


def ensure_response(response, status, *, label):
    require(response.status_code == status, f"{label} returned HTTP {response.status_code}, expected {status}.")
    return response.json()


def verify_unenrolled(send, api_key):
    app = firebase_admin.initialize_app(adc_credentials.ApplicationDefault(), {"projectId": PROJECT})
    user = None
    try:
        password = secrets.token_urlsafe(32)
        user = auth.create_user(email=f"p0112-unenrolled-{uuid4().hex}@bhashakarya.example",
                                password=password, email_verified=False, app=app)
        login = sign_in(api_key, user.email, password)
        require(login.ok, "Could not sign in the isolated Auth-only test identity.")
        account = {"Authorization": f"Bearer {login.json()['idToken']}"}
        send("GET", API + "/auth/me", account=account, expected=403)
        auth.update_user(user.uid, disabled=True, app=app)
        send("GET", API + "/auth/me", account=account, expected=401)
        print("An unenrolled Firebase identity was denied; its disabled token was then rejected.")
    finally:
        if user is not None:
            auth.update_user(user.uid, disabled=True, app=app)
        firebase_admin.delete_app(app)


def test_service(session, url, token, api_key, *, probe_writes=False, hardened=False, public=False, read_only=False,
                 bounded_live=False):
    def send(method, path, *, account=None, signed=True, expected=200, headers=None, **options):
        all_headers = {"X-Serverless-Authorization": f"Bearer {token}"} if signed and token else {}
        all_headers.update(account or {})
        all_headers.update(headers or {})
        result = session.request(
            method, url + path, headers=all_headers, timeout=25, allow_redirects=False, **options,
        )
        if expected == (401, 403):
            require(result.status_code in expected, "Unauthenticated Cloud Run invocation was not rejected.")
            return None
        return ensure_response(result, expected, label=f"{method} {path}")

    if not public:
        send("GET", "/health", signed=False, expected=(401, 403))
    require(send("GET", "/health") == {"status": "ok"}, "Unexpected health response.")
    if hardened:
        send("GET", "/ready", expected=401)
        for route in ("/", "/docs", "/redoc", "/openapi.json"):
            result = send("GET", route, expected=404)
            require(result["error"]["code"] == "NOT_FOUND", f"Unexpected error body for {route}.")
        send("POST", API + "/contexts", data=b"x" * 65537, expected=413)
        for origin in (ORIGIN, "https://bhashakarya-hackathon.firebaseapp.com", "https://outside.example"):
            preflight = session.options(url + API + "/contexts", timeout=20, headers={
                **({"X-Serverless-Authorization": f"Bearer {token}"} if token else {}),
                "Origin": origin, "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Authorization,Content-Type,Idempotency-Key",
            })
            require((preflight.headers.get("Access-Control-Allow-Origin") == origin)
                    == (origin != "https://outside.example"), "CORS origin isolation failed.")
        print("Hardened readiness, expected root and docs 404s, bounded bodies and exact CORS origins passed.")
    else:
        require(send("GET", "/ready") == {"status": "ready"}, "Managed providers not ready.")
    send("GET", API + "/auth/me", expected=401)
    send("GET", API + "/auth/me", expected=401, account={"Authorization": "Bearer invalid-token"})
    print("Protected FastAPI routes denied missing and invalid Firebase credentials.")
    if hardened and not read_only:
        verify_unenrolled(send, api_key)

    employees = read_collection(DEFAULT_DATA, "employees")
    accounts = {}
    for uid in DEMO_UIDS:
        employee = employees[uid]
        account = credentials(api_key, uid, employee)
        profile = send("GET", API + "/auth/me", account=account)
        require(all(profile.get(key) == value for key, value in {
            "uid": uid, "role": employee["role"], "plant_ids": employee["plant_ids"], "mode": "cloud",
        }.items()), "Runtime Firebase employee profile differs from fixtures.")
        accounts[employee["role"]] = account
    tech = accounts["technician"]
    if hardened:
        require(send("GET", "/ready", account=tech) == {"status": "ready"}, "Managed providers not ready.")
    send("GET", API + "/approvals?plant_id=plant-a", account=accounts["supervisor"])
    send("GET", API + "/approvals?plant_id=plant-a", account=tech, expected=403)
    send("GET", API + "/approvals?plant_id=plant-a", account=accounts["administrator"], expected=403)
    send("GET", API + "/dashboard?plant_id=plant-b", account=tech, expected=403)
    send("GET", API + "/dashboard?plant_id=plant-a", account=tech)
    if public:
        events = send("GET", API + "/activity?plant_id=plant-a&limit=50", account=tech)["items"]
        if any(event["event_type"] == "action_invalidated" for event in events):
            print("The hosted technician could read a persisted action invalidation audit event.")
    print("All three roles signed in. Supervisor-only and plant-scope enforcement passed.")

    for equipment in ("a-c-07", "a-c-08"):
        send("GET", API + f"/equipment/{equipment}", account=tech)
    send("GET", API + "/equipment/a-c-07/history", account=tech)
    stock_path = API + "/inventory?plant_id=plant-a&part_id=sp-006&warehouse_id=wh-a-01"
    baseline_stock = send("GET", stock_path, account=tech)
    source = send("POST", API + "/knowledge/search", account=tech, json={
        "plant_id": "plant-a", "equipment_id": "a-c-07", "query": "conveyor overheating",
    })
    require(bool(source["citations"]), "Managed knowledge search returned no citations.")
    catalog = send("GET", API + "/catalog?plant_id=plant-a", account=tech)
    require(any(row["id"] == "sp-005" and "sp-006" in row["alternatives"].get("a-c-08", [])
                for row in catalog["parts"]), "Approved C-08 alternate is missing.")
    for resource in ("work-orders", "transfers", "procurement-requests"):
        send("GET", API + f"/{resource}?plant_id=plant-a", account=tech)
    if public:
        unsupported = send("GET", API + "/procurement?plant_id=plant-a", account=tech, expected=404)
        require(unsupported["error"]["code"] == "NOT_FOUND", "Unexpected procurement route response.")
    print("Managed equipment, maintenance, stock, grounded knowledge, alternate and workflow retrieval passed.")

    config = send("GET", API + "/agent/config", account=tech)
    expected = {"provider": "gemini_live" if bounded_live else "mock", "voice_enabled": bounded_live}
    require(config == expected, "Unexpected serving provider or technician voice policy.")
    if bounded_live:
        for role in ("supervisor", "administrator"):
            role_config = send("GET", API + "/agent/config", account=accounts[role])
            require(role_config == {"provider": "gemini_live", "voice_enabled": False}, "Voice scope includes an unauthorized role.")
    for origin in (ORIGIN, "https://outside.example") if hardened else (ORIGIN,):
        try:
            infrastructure = {"X-Serverless-Authorization": f"Bearer {token}"} if token else {}
            with connect(url.replace("https://", "wss://", 1) + API + "/ws/voice", origin=origin, open_timeout=10,
                         additional_headers=infrastructure) as socket:
                require(bounded_live and origin == ORIGIN, "Unauthorized origin or mock socket upgraded.")
                socket.send(json.dumps({"v": 1, "id": str(uuid4()), "type": "session.start", "payload": {
                    "ticket": "a" * 43, "locale": "en-IN", "mode": "push_to_talk",
                }}))
                error = json.loads(socket.recv(timeout=10))
                require(error["type"] == "error" and error["payload"]["code"] == "VOICE_AUTH_REQUIRED",
                        "A native socket accepted an unauthenticated client.")
        except InvalidStatus as rejected:
            require(rejected.response.status_code == 403, "Unexpected WebSocket handshake rejection.")
            require(not bounded_live or origin != ORIGIN, "The intended live origin was unexpectedly denied.")
    print("WSS origin and authentication controls passed without requesting inference.")
    if not probe_writes:
        print("Serving provider and scopes verified. No smoke writes requested.")
        return

    context = send("POST", API + "/contexts", account=tech, expected=201, json={
        "plant_id": "plant-a", "equipment_id": "a-c-07",
    })
    path = API + "/contexts/" + context["session_id"]
    turn = send("POST", path + "/agent-turns", account=tech, json={
        "context_version": 0, "turn_id": str(uuid4()), "text": "conveyor overheating",
        "locale": "en-IN", "allow_proposal": False,
    })
    require(turn["provider"] == "mock" and turn["events"] and not turn.get("proposal"), "Mock turn failed.")
    draft_input = {
        "kind": "work_order", "plant_id": "plant-a", "session_id": context["session_id"],
        "context_version": 0, "payload": {
            "equipment_id": "a-c-07", "issue": "Isolated deployment smoke draft", "priority": "routine",
        },
    }
    idempotency = {"Idempotency-Key": str(uuid4())}
    draft = send("POST", API + "/actions", account=tech, expected=201, headers=idempotency, json=draft_input)
    duplicate = send("POST", API + "/actions", account=tech, expected=201, headers=idempotency, json=draft_input)
    require(draft == duplicate and draft["status"] == "proposed" and not draft.get("receipt"),
            "Draft idempotency or confirmation boundary failed.")
    change = send("PATCH", path, account=tech, json={"context_version": 0, "equipment_id": "a-c-08"})
    require(change["context_version"] == 1, "The context correction did not change the revision.")
    action = send("GET", API + "/actions/" + draft["id"], account=tech)
    require(action["status"] == "invalidated" and not action.get("receipt"), "Obsolete draft is still actionable.")
    if hardened:
        send("POST", API + "/actions/" + draft["id"] + "/confirm", account=tech, expected=409,
             headers={"Idempotency-Key": str(uuid4())}, json={
                 "decision": "confirm", "context_version": 0, "payload_hash": draft["payload_hash"],
             })
    saved = send("GET", path, account=tech)
    require(saved["equipment_id"] == "a-c-08", "Context reconnect read failed.")
    error = send("POST", API + "/voice/tickets", account=tech, expected=503, headers={"Origin": ORIGIN},
                 json={"plant_id": "plant-a", "session_id": context["session_id"], "context_version": 1})
    require(error.get("error", {}).get("code") == "VOICE_UNAVAILABLE", "Mock revision exposed native voice.")
    require(send("GET", stock_path, account=tech) == baseline_stock, "The smoke changed baseline stock.")
    print("Mock events, isolated Firestore writes, idempotency, stale draft invalidation, context recovery and voice gate passed.")
    print("Only the explicitly requested smoke context and its invalidated draft/audit were recorded. No business transaction was committed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, choices=[PROJECT])
    probes = parser.add_mutually_exclusive_group()
    probes.add_argument("--probe-writes", action="store_true", help="Create an isolated smoke context and uncommitted draft.")
    probes.add_argument("--read-only", action="store_true", help="Reuse enrolled accounts without creating test identities or business records.")
    parser.add_argument("--hardened", action="store_true")
    parser.add_argument("--public", action="store_true")
    parser.add_argument("--bounded-live", action="store_true")
    args = parser.parse_args()
    if args.bounded_live and not (args.public and args.read_only):
        parser.error("--bounded-live requires --public --read-only")
    guard(args.project)
    service = json.loads(gcloud("run", "services", "describe", SERVICE, f"--project={PROJECT}",
                               f"--region={REGION}", "--format=json"))
    require(service["metadata"]["name"] == SERVICE, "Unexpected Cloud Run service.")
    url = service["status"]["url"]
    parsed = urlsplit(url)
    require(parsed.scheme == "https" and parsed.hostname and parsed.hostname.endswith(".run.app")
            and not any((parsed.username, parsed.password, parsed.path, parsed.query, parsed.fragment)),
            "Unexpected Cloud Run service URL.")
    token = None if args.public else gcloud("auth", "print-identity-token", f"--project={PROJECT}", "--quiet")
    require(args.public or token.count(".") == 2, "Could not obtain an infrastructure identity token.")
    api_key, _ = cloud_auth()
    with requests.Session() as session:
        test_service(session, url, token, api_key, probe_writes=args.probe_writes,
                     hardened=args.hardened or args.public, public=args.public, read_only=args.read_only,
                     bounded_live=args.bounded_live)


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        raise SystemExit(str(error)) from None
    except Exception as error:
        raise SystemExit(f"Cloud Run verification failed: {type(error).__name__}") from None
