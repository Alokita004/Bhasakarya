"""Create or verify the approved synthetic fixtures in the managed demo project."""
import argparse
import os
from datetime import datetime, timezone

import firebase_admin
from firebase_admin import auth, credentials
from google.api_core.exceptions import AlreadyExists, Conflict
from google.cloud import firestore

from cloud_demo_credentials import demo_password
from dataset_common import COUNTS, DEFAULT_DATA, TIMESTAMPS, read_collection
from validate_dataset import validate

PROJECT = "bhashakarya-hackathon"
DEMO_UIDS = ("demo-a-01", "demo-a-04", "demo-a-05")
EMPLOYEE_SCOPE = ("data_origin", "auth_uid", "email", "role", "plant_ids", "active")


def guard(project):
    if project != PROJECT:
        raise ValueError("Cloud seeding requires the approved demo project.")
    if any(os.getenv(name) for name in (
        "FIRESTORE_EMULATOR_HOST", "FIREBASE_AUTH_EMULATOR_HOST", "VITE_FIREBASE_AUTH_EMULATOR_URL"
    )):
        raise ValueError("Cloud seeding rejects inherited emulator settings.")


def create_auth_users(app, employees):
    created = 0
    for uid in DEMO_UIDS:
        employee = employees[uid]
        try:
            user = auth.get_user(uid, app=app)
        except auth.UserNotFoundError:
            password = demo_password(uid, create=True)
            try:
                user = auth.create_user(
                    uid=uid, email=employee["email"], display_name=employee["display_name"],
                    password=password, disabled=False, email_verified=False, app=app,
                )
                created += 1
            except (auth.UidAlreadyExistsError, auth.EmailAlreadyExistsError):
                user = auth.get_user(uid, app=app)
        if user.uid != uid or user.email != employee["email"] or user.disabled:
            raise ValueError(f"Cloud Auth identity conflict for {uid}. The existing account was preserved.")
    return created


def managed_value(value, field=None):
    if isinstance(value, str) and field in TIMESTAMPS:
        return datetime.fromisoformat(value)
    if isinstance(value, dict):
        return {name: managed_value(item, name) for name, item in value.items()}
    if isinstance(value, list):
        return [managed_value(item) for item in value]
    return value


def seed_records(root, client, employees):
    stats = {}
    for collection in COUNTS:
        baseline = employees if collection == "employees" else read_collection(root, collection)
        records = {uid: managed_value(row) for uid, row in baseline.items()}
        if collection == "inventory":
            observation = datetime.now(timezone.utc).replace(microsecond=0)
            for row in records.values():
                row["observed_at"] = observation
        target = client.collection(collection)
        existing = {snapshot.id: snapshot.to_dict() for snapshot in target.stream()}
        if collection == "employees":
            for uid in existing.keys() & records.keys():
                if any(existing[uid].get(field) != records[uid].get(field) for field in EMPLOYEE_SCOPE):
                    raise ValueError(f"Employee authorization conflict for {uid}. Existing profile preserved.")
        missing = sorted(records.keys() - existing.keys())
        created = set()
        for start in range(0, len(missing), 75):
            batch_ids = missing[start:start + 75]
            batch = client.batch()
            for uid in batch_ids:
                batch.create(target.document(uid), records[uid])
            try:
                batch.commit()
                created.update(batch_ids)
            except (AlreadyExists, Conflict):
                for uid in batch_ids:
                    try:
                        target.document(uid).create(records[uid])
                    except (AlreadyExists, Conflict):
                        continue
                    created.add(uid)
        actual = {snapshot.id: snapshot.to_dict() for snapshot in target.stream()}
        if records.keys() - actual.keys() or any(actual[uid] != records[uid] for uid in created):
            raise ValueError(f"Managed read-back failed for {collection}.")
        if any(actual.get(uid) != row for uid, row in existing.items()):
            raise ValueError(f"Existing records changed concurrently in {collection}. Review before continuing.")
        stats[collection] = (len(actual), len(created))
        print(f"{collection}: {len(records)} fixture IDs verified, {len(actual)} total, {len(created)} created")
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cloud", action="store_true", required=True)
    parser.add_argument("--project", required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--auth-only", action="store_true")
    args = parser.parse_args()
    guard(args.project)
    validate(DEFAULT_DATA)
    employees = read_collection(DEFAULT_DATA, "employees")
    for uid, row in employees.items():
        row["active"] = row["active"] and uid in DEMO_UIDS
    if args.dry_run:
        print(f"Validated {sum(COUNTS.values())} local fixtures and {len(DEMO_UIDS)} cloud accounts. No cloud requests.")
        return
    app = firebase_admin.initialize_app(credentials.ApplicationDefault(), {"projectId": args.project})
    try:
        count = create_auth_users(app, employees)
        print(f"Cloud demo identities: {count} created, {len(DEMO_UIDS)} verified. Passwords preserved on existing accounts.")
        if not args.auth_only:
            client = firestore.Client(project=args.project, database="(default)")
            try:
                stats = seed_records(DEFAULT_DATA, client, employees)
                print(f"Managed seed: {sum(a for a, _ in stats.values())} documents, {sum(b for _, b in stats.values())} created.")
            finally:
                client.close()
    finally:
        firebase_admin.delete_app(app)


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        raise SystemExit(str(error)) from None
    except Exception as error:
        raise SystemExit(f"Managed seed failed: {type(error).__name__}") from None
