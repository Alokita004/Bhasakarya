"""Verify managed Firebase Auth and Firestore through the application boundary."""
import argparse
import sys
from uuid import uuid4

import google.auth
import firebase_admin
import requests
from fastapi.testclient import TestClient
from firebase_admin import auth, credentials as admin_credentials
from google.api_core.exceptions import AlreadyExists
from google.auth.transport.requests import AuthorizedSession
from google.cloud import firestore

from cloud_demo_credentials import demo_password
from dataset_common import DEFAULT_DATA, ROOT, read_collection
from seed_cloud import DEMO_UIDS, PROJECT, guard

sys.path.insert(0, str(ROOT))
from backend.app.config import Settings
from backend.app.main import create_app

APP_ID = "1:13979720422:web:00eadf9767bbb4f442b927"
AUTH = "https://identitytoolkit.googleapis.com"
CONFIG = f"{AUTH}/admin/v2/projects/{PROJECT}/config"
SDK = f"https://firebase.googleapis.com/v1beta1/projects/{PROJECT}/webApps/{APP_ID}/config"
FIRESTORE = f"https://firestore.googleapis.com/v1/projects/{PROJECT}/databases/(default)/documents"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def settings():
    return Settings.from_env({
        "APP_MODE": "cloud", "APP_ENV": "cloud", "FIREBASE_PROJECT_ID": PROJECT,
        "GOOGLE_CLOUD_PROJECT": PROJECT, "GCP_PROJECT_ID": PROJECT, "DATABASE_PROVIDER": "firestore_cloud",
        "AUTH_PROVIDER": "firebase_cloud", "FRONTEND_ORIGINS": f"https://{PROJECT}.web.app",
    })


def cloud_auth(disable_signup=False):
    adc, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    with AuthorizedSession(adc) as session:
        config = session.get(CONFIG, timeout=15)
        require(config.ok, f"Firebase config read failed: {config.status_code}")
        doc = config.json()
        tier = doc.get("subtype")
        require(tier in (None, "SUBTYPE_UNSPECIFIED", "FIREBASE_AUTH", "IDENTITY_PLATFORM"),
                f"Unexpected Firebase Auth subtype {tier!r}.")
        sign_in = doc.get("signIn", {})
        require(sign_in.get("email", {}).get("enabled") and sign_in["email"].get("passwordRequired")
                and not sign_in.get("anonymous", {}).get("enabled") and not sign_in.get("phoneNumber", {}).get("enabled"),
                "Expected password-only Firebase sign-in configuration.")
        for provider_collection in ("defaultSupportedIdpConfigs", "oauthIdpConfigs", "inboundSamlConfigs"):
            providers = session.get(f"{AUTH}/admin/v2/projects/{PROJECT}/{provider_collection}", timeout=15)
            require(providers.ok, f"Provider inventory failed: {provider_collection} HTTP {providers.status_code}")
            documentation = providers.json()
            require(not documentation.get("nextPageToken") and not any(
                entry.get("enabled")
                for group in documentation.values() if isinstance(group, list) for entry in group
            ), "Unexpected extra Firebase Authentication provider.")
        signup_disabled = doc.get("client", {}).get("permissions", {}).get("disabledUserSignup", False)
        if disable_signup and not signup_disabled:
            update = session.patch(
                CONFIG, params={"updateMask": "client.permissions.disabledUserSignup"},
                json={"client": {"permissions": {"disabledUserSignup": True}}}, timeout=15,
            )
            verify = session.get(CONFIG, timeout=15)
            require(verify.ok and verify.json().get("subtype") == tier, "Auth product tier verification failed.")
            signup_disabled = verify.json().get("client", {}).get("permissions", {}).get("disabledUserSignup", False)
            print(f"Signup restriction request: HTTP {update.status_code}; server flag {signup_disabled}")
        sdk = session.get(SDK, timeout=15)
        require(sdk.ok and sdk.json().get("projectId") == PROJECT, "Firebase web app config verification failed.")
        print(f"Firebase Auth: subtype={tier or 'not returned'}, email/password only, signup disabled flag={signup_disabled}")
        return sdk.json()["apiKey"], signup_disabled


def sign_in(key, email, password):
    return requests.post(
        f"{AUTH}/v1/accounts:signInWithPassword", params={"key": key},
        json={"email": email, "password": password, "returnSecureToken": True}, timeout=15,
    )


def credentials(api_key, uid, employee):
    login = sign_in(api_key, employee["email"], demo_password(uid))
    require(login.ok, f"Demo login failed for {uid}: HTTP {login.status_code}")
    data = login.json()
    require(data.get("localId") == uid, f"Firebase UID mismatch for {uid}")
    return {"Authorization": f"Bearer {data['idToken']}"}


def verify_adc():
    client = firestore.Client(project=PROJECT, database="(default)")
    try:
        ref = client.collection("deployment_checks").document("p010-2")
        marker = {"phase": "P010.2", "data_origin": "synthetic", "operation": "adc-create-read"}
        try:
            ref.create(marker)
        except AlreadyExists:
            pass
        require(ref.get().to_dict() == marker, "Managed write/read verification record differs.")
    finally:
        client.close()
    print("Managed Firestore ADC: controlled create/read marker matched.")


def verify_unlisted(client, key, employees):
    headers = credentials(key, DEMO_UIDS[0], employees[DEMO_UIDS[0]])
    for route in ("/api/v1/auth/me", "/api/v1/equipment?plant_id=plant-a"):
        require(client.get(route, headers=headers).status_code == 403, "Unlisted Firebase UID gained API access.")
    action = client.post("/api/v1/contexts", headers=headers,
                         json={"plant_id": "plant-a", "equipment_id": "a-c-07"})
    require(action.status_code == 403, "Unlisted Firebase UID was not denied an operation.")
    print("Valid Firebase login before employee seed: protected reads and operation all returned 403.")


def verify_fresh_signup(api_key, client):
    app = firebase_admin.initialize_app(admin_credentials.ApplicationDefault(), {"projectId": PROJECT})
    email = f"signup-check-{uuid4().hex}@bhashakarya.example"
    try:
        try:
            auth.get_user_by_email(email, app=app)
        except auth.UserNotFoundError:
            pass
        else:
            raise ValueError("Fresh test address already exists. No signup attempted.")
        try:
            result = requests.post(
                f"{AUTH}/v1/accounts:signUp", params={"key": api_key},
                json={"email": email, "password": uuid4().hex, "returnSecureToken": True}, timeout=15,
            )
            body = result.json()
            if result.ok and body.get("idToken"):
                headers = {"Authorization": f"Bearer {body['idToken']}"}
                require(client.get("/api/v1/auth/me", headers=headers).status_code == 403,
                        "Unenrolled signup unexpectedly accessed the API.")
            reason = body.get("error", {}).get("message")
            require(result.status_code == 400 and reason == "ADMIN_ONLY_OPERATION",
                    f"Fresh signup was not denied as admin-only (HTTP {result.status_code}).")
            print("Fresh-address signup: HTTP 400 ADMIN_ONLY_OPERATION.")
        finally:
            try:
                account = auth.get_user_by_email(email, app=app)
            except auth.UserNotFoundError:
                print("Fresh-address check: no Firebase Auth identity persisted.")
            else:
                auth.update_user(account.uid, disabled=True, app=app)
                print("Unexpected signup: the isolated synthetic identity was disabled.")
    finally:
        firebase_admin.delete_app(app)


def verify_seeded(client, key, employees):
    require(client.get("/ready").status_code == 200, "Cloud API dependencies are not ready.")
    authorization = {}
    for uid in DEMO_UIDS:
        employee = employees[uid]
        headers = credentials(key, uid, employee)
        authorization[employee["role"]] = headers
        result = client.get("/api/v1/auth/me", headers=headers)
        require(result.is_success and all(result.json()[field] == value for field, value in
            {"uid": uid, "mode": "cloud", "role": employee["role"], "plant_ids": employee["plant_ids"]}.items()),
            f"Employee profile mismatch for {uid} (HTTP {result.status_code}, "
            f"{result.json().get('error', {}).get('code', 'scope mismatch')}).")
        print(f"{employee['role']}: signed in and verified role, UID and plant scope")
    tech = authorization["technician"]
    require(client.get("/api/v1/approvals?plant_id=plant-a", headers=tech).status_code == 403, "Technician saw the approval queue.")
    require(client.get("/api/v1/approvals?plant_id=plant-a", headers=authorization["administrator"]).status_code == 403,
            "Administrator bypassed the supervisor role.")
    require(client.get("/api/v1/approvals?plant_id=plant-a", headers=authorization["supervisor"]).is_success,
            "Supervisor queue unavailable.")
    require(client.get("/api/v1/equipment?plant_id=plant-b", headers=tech).status_code == 403, "Technician crossed plant boundary.")
    for equipment in ("a-c-07", "a-c-08"):
        require(client.get(f"/api/v1/equipment/{equipment}", headers=tech).is_success, f"Missing {equipment}.")
    for part, warehouse, qty in (("sp-001", "wh-a-01", 0), ("sp-006", "wh-a-01", 5)):
        result = client.get(f"/api/v1/inventory?plant_id=plant-a&part_id={part}&warehouse_id={warehouse}", headers=tech)
        require(result.is_success and len(result.json()["items"]) == 1 and result.json()["items"][0]["available_qty"] == qty,
                f"Unexpected baseline inventory for {part}.")
    denied_read = requests.get(f"{FIRESTORE}/plants/plant-a", headers=tech, timeout=15)
    # The existence precondition prevents a write even if the rules are misconfigured.
    denied_write = requests.patch(f"{FIRESTORE}/deployment_checks/absent-{uuid4().hex}",
                                  params={"currentDocument.exists": "true"}, headers=tech, json={"fields": {}}, timeout=15)
    require(denied_read.status_code == denied_write.status_code == 403, "Firestore Security Rules did not deny both browser operations.")
    print("RBAC, plant isolation, C-07/C-08, inventory and direct Firestore read/write denial passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--stage", choices=("unlisted", "seeded", "signup"), required=True)
    args = parser.parse_args()
    guard(args.project)
    key, signup_disabled = cloud_auth(disable_signup=args.stage == "unlisted")
    if args.stage == "signup":
        require(signup_disabled, "Server signup restriction is not enabled.")
        with TestClient(create_app(settings())) as client:
            verify_fresh_signup(key, client)
            verify_seeded(client, key, read_collection(DEFAULT_DATA, "employees"))
        return
    verify_adc()
    employees = read_collection(DEFAULT_DATA, "employees")
    email = employees[DEMO_UIDS[0]]["email"]
    bad_login = sign_in(key, email, "invalid-" + uuid4().hex)
    require(bad_login.status_code == 400 and not bad_login.json().get("idToken"), "Invalid credentials were not rejected.")
    print("Incorrect password rejected.")
    if signup_disabled:
        # An existing address prevents account creation even if the restriction is ineffective.
        signup = requests.post(f"{AUTH}/v1/accounts:signUp", params={"key": key},
                               json={"email": email, "password": uuid4().hex}, timeout=15)
        reason = signup.json().get("error", {}).get("message")
        require(signup.status_code == 400 and reason in {
            "ADMIN_ONLY_OPERATION", "EMAIL_EXISTS", "OPERATION_NOT_ALLOWED"
        }, "Existing-address signup was not rejected as expected.")
        print(f"Public signup with an existing address: HTTP 400 {reason}; configuration flag is enabled.")
    with TestClient(create_app(settings())) as client:
        if args.stage == "unlisted":
            verify_unlisted(client, key, employees)
        else:
            verify_seeded(client, key, employees)


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        raise SystemExit(str(error)) from None
    except Exception as error:
        raise SystemExit(f"Managed verification failed: {type(error).__name__}") from None
