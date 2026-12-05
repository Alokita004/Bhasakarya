"""Serve the real API with an isolated, freshly dated synthetic test database."""
import os
import re
import sys
from datetime import datetime, timezone
from uuid import uuid4

import uvicorn
from dotenv import dotenv_values
from google.auth.credentials import AnonymousCredentials
from google.cloud import firestore

from dataset_common import COUNTS, DATE, DEFAULT_DATA, ROOT, TIMESTAMPS, read_collection
from local_emulators import Endpoint

sys.path.insert(0, str(ROOT))

from backend.app.config import Settings
from backend.app.db.repository import FirestoreStore
from backend.app.dependencies import Services
from backend.app.main import create_app
from backend.app.security.identity import FirebaseIdentity
from backend.app.ws.voice import MAX_FRAME


def main():
    environment = dict(os.environ)
    for name, value in {
        "APP_MODE": "local", "FIREBASE_PROJECT_ID": "demo-bhashakarya",
        "FIRESTORE_EMULATOR_HOST": "127.0.0.1:8080", "FIREBASE_AUTH_EMULATOR_HOST": "127.0.0.1:9099",
    }.items():
        environment.setdefault(name, value)
    ports = {}
    for key, default in (("BK_E2E_FRONTEND_PORT", "5174"), ("BK_E2E_BACKEND_PORT", "8001")):
        raw = environment.get(key, default)
        if not raw.isdecimal() or not 1024 <= int(raw) <= 65535:
            raise ValueError(f"{key} must be an unprivileged TCP port.")
        ports[key] = int(raw)
    environment.update(FRONTEND_ORIGINS=f"http://127.0.0.1:{ports['BK_E2E_FRONTEND_PORT']}",
                       BACKEND_HOST="127.0.0.1", BACKEND_PORT=str(ports["BK_E2E_BACKEND_PORT"]))
    if environment.get("AGENT_PROVIDER") == "gemini_live":
        local = dotenv_values(ROOT / ".env", interpolate=False)
        for name in ("GEMINI_API_KEY", "GEMINI_MODEL"):
            if not environment.get(name) and local.get(name):
                environment[name] = local[name]
    settings = Settings.from_env(environment)
    settings.activate_local()
    database = os.environ.get("BK_E2E_DATABASE") or "test-p007-" + uuid4().hex[:16]
    if not re.fullmatch(r"test-p007-[0-9a-f]{16}", database):
        raise ValueError("Use a uniquely generated frontend test database.")
    sdk = firestore.Client(project=settings.project, database=database, credentials=AnonymousCredentials())
    store = FirestoreStore(sdk)
    cleanup = f"/emulator/v1/projects/{settings.project}/databases/{database}/documents"
    identity = None
    try:
        delta = datetime.now(timezone.utc) - DATE
        rows = []
        for collection in COUNTS:
            for key, source in read_collection(DEFAULT_DATA, collection).items():
                row = {name:datetime.fromisoformat(value) if name in TIMESTAMPS else value
                       for name,value in source.items()}
                if collection == "inventory":
                    row["observed_at"] += delta
                rows.append((collection,key,row))
        for index in range(0,len(rows),100):
            batch = sdk.batch()
            for collection,key,row in rows[index:index+100]:
                batch.create(sdk.collection(collection).document(key),row)
            batch.commit(timeout=15)
        identity = FirebaseIdentity(settings)
        uvicorn.run(create_app(settings,Services(settings,store,identity)),
                    host=settings.host, port=settings.port, access_log=False, log_level="warning",
                    ws_max_size=MAX_FRAME, ws_max_queue=16)
    finally:
        if identity is None:
            store.close()
        Endpoint(8080).request("DELETE",cleanup,allowed=(200,204))


if __name__ == "__main__":
    main()
