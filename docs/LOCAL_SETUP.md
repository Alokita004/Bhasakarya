# Local setup

## Phase 1 workstation inventory

| Tool | Observed | Follow-up |
| --- | --- | --- |
| Python | Anaconda Python 3.11.5 runs at `%USERPROFILE%\anaconda3\python.exe`. Plain `python` resolves to the Microsoft Store alias. `py -3.13` points to a missing executable, and `py -3.14` failed to select a runtime. | Use the verified executable to create a project venv, or fix the Python path when backend setup starts. Use Python 3.11 as the baseline. |
| Node.js | 22.16.0 | Meets the documented Vite Node 22 minimum. [Vite prerequisites](https://vite.dev/guide/) |
| npm | 10.9.2 | Available for future lockfile-based installs. |
| Java | 19.0.1 on PATH, JDK 18 also present | Adopt JDK 21+ as the project baseline before Phase 3. Firebase documents the upcoming Firestore emulator requirement. [Firestore emulator documentation](https://firebase.google.com/docs/emulator-suite/connect_firestore) |
| Git | 2.41.0.windows.1 | Workspace repository initialized on `main`. |
| Firebase CLI | No command on PATH and no global `firebase-tools` found | Pin a repo-local CLI in Phase 3. |

Repeat version checks with `python --version`, `node --version`, `npm --version`, `java -version`, `git --version` and `firebase --version` when the CLI is available. In PowerShell the verified fallback is `& "$env:USERPROFILE\anaconda3\python.exe" --version`.

## Local configuration contract

Use a fresh local environment derived from [the template](../.env.example) when the runtime exists. Load backend configuration from the repository root or explicit process variables. Supply only public `VITE_*` values to the frontend build. Both sides validate mode and project at startup. The frontend uses a demo-only Firebase client configuration and attaches to the Auth emulator before sign-in or token acquisition. The backend requires loopback Firestore/Auth host:port values with no scheme and a matching local origin. Browser and backend Auth settings must resolve to the same local service. Use one loopback hostname consistently for browser navigation and CORS. Local browsers communicate with FastAPI on port 8000 and Vite on port 5173 under the proposed defaults.

Local mode requires `APP_MODE=local`, `FIREBASE_PROJECT_ID=demo-bhashakarya`, `DATABASE_PROVIDER=firestore_emulator`, `AUTH_PROVIDER=firebase_emulator`, `KNOWLEDGE_PROVIDER=local_files`, `AI_PROVIDER=mock` and Firestore-backed business adapters. Restrict emulator bindings to loopback. Reject populated cloud settings, cloud selectors and inherited Google credential/project configuration. Never let the SDK silently fall back to production. Resolve `LOCAL_KNOWLEDGE_DIR` against the repo root and validate paths against the dataset manifest. Firebase emulator host values omit the scheme. [Firestore emulator configuration](https://firebase.google.com/docs/emulator-suite/connect_firestore) · [Authentication emulator configuration](https://firebase.google.com/docs/emulator-suite/connect_auth)

Phase 3 tooling uses the existing provider names. `APP_ENV=local` and `GOOGLE_CLOUD_PROJECT=demo-bhashakarya` are explicit local aliases. The seed guard recognizes the local-only aliases `DATABASE_PROVIDER=firestore` and `KNOWLEDGE_PROVIDER=local`, while the template keeps the canonical selectors. Both local knowledge path variables point to the existing `datasets/knowledge` tree. Phase 4 and Phase 6 add application startup commands.

## Windows tooling

Use Python 3.11, Node.js 22.12+, npm and JDK 21+. The Firebase CLI is pinned to 15.36.0 in the npm lockfile. Java 19 on the system path is insufficient for that CLI. Download a Windows x64 JDK 21 ZIP for your architecture, verify the vendor checksum, then extract it so the JDK root is immediately inside `.tools/java/`, or set `JAVA_HOME` to an existing JDK 21+ installation. The wrapper prefers the workspace JDK. [Temurin downloads](https://adoptium.net/en-GB/marketplace?arch=x64&os=windows&version=21)

```powershell
$python = Join-Path $env:USERPROFILE 'anaconda3/python.exe'
& $python -m venv .venv
& ./.venv/Scripts/python.exe -m pip install -r requirements-local.txt
npm ci --cache ./.tools/npm-cache
& ./scripts/firebase_local.ps1 -Mode version
```

If your normal `python` command works with the supported version, use it to create `.venv`. Initial dependency and emulator package downloads require network access. The local emulators and data tasks can then run from cached dependencies without cloud credentials.

## Generate and validate fixtures

```powershell
& ./.venv/Scripts/python.exe scripts/run_dataset_pipeline.py
& ./.venv/Scripts/python.exe scripts/validate_dataset.py --report
& ./.venv/Scripts/python.exe scripts/dataset_summary.py
& ./.venv/Scripts/python.exe -m pytest -q -m 'not emulator'
```

## Start and seed

In a dedicated PowerShell window at the repository root, run the wrapper and keep it open. It validates the project and loopback port configuration before launch.

```powershell
& ./scripts/firebase_local.ps1
```

### Firestore binary fallback

Use this route when the Firebase distribution bucket is unreachable. It runs Firestore 1.23.0 from the official Google Cloud SDK component with Firebase CLI 15.36.0. Extract a verified Java 25+ runtime ZIP so its root is immediately inside `.tools/java25/`, or point `JAVA_HOME` to an existing Java 25+ runtime. The wrapper verifies the component JAR before launch and disables the UI in this mode. Firestore, Auth and the Hub retain their local ports. [Cloud Firestore emulator release notes](https://docs.cloud.google.com/sdk/docs/release-notes#59200_2026-11-03) · [Temurin downloads](https://adoptium.net/en-GB/marketplace?arch=x64&os=windows&version=25)

```powershell
$null = New-Item -ItemType Directory -Force .tools/cloud-sdk-firestore
$archive = '.tools/cloud-sdk-firestore.tar.gz'
$url = 'https://dl.google.com/dl/cloudsdk/channels/rapid/components/google-cloud-sdk-cloud-firestore-emulator-20261030071842.tar.gz'
curl.exe --fail --location --output $archive $url
if ($LASTEXITCODE -ne 0) { throw 'Failed to download the Firestore component.' }
if ((Get-FileHash -LiteralPath $archive).Hash -ine 'f92f5fc07cc2d7e1f1e11045ee2b3908d3401c45aaed2ea6bd50b0a9898b6f3b') { throw 'Firestore component checksum mismatch.' }
tar.exe -xf $archive -C .tools/cloud-sdk-firestore
if ($LASTEXITCODE -ne 0) { throw 'Failed to unpack the Firestore component.' }
& ./scripts/firebase_local.ps1 -UseFirestoreFallback
```

For a fallback restore or deliberate reset, add `-UseFirestoreFallback` to the corresponding start command below.

### Load fixtures and log in

Firestore listens on `127.0.0.1:8080`, Auth on `127.0.0.1:9099`, and the Hub on `127.0.0.1:4400`. The default configuration serves the UI on `127.0.0.1:4000`. Firebase also starts a local logging helper on port 4500 and Firestore WebSocket support on port 9150. Ports 8000 and 5173 are reserved for the future app. If a port is in use, inspect its process and use a separate approved session. The wrapper leaves other processes alone.

In a second PowerShell window at the repository root, create a local-only password if one is absent, then load it for Auth seeding and sign-in tests. Reuse the same password for a restored snapshot.

```powershell
. ./scripts/demo_env.ps1
$null = New-Item -ItemType Directory -Force .tools
if (-not (Test-Path -LiteralPath .tools/demo-password.txt)) {
    & ./.venv/Scripts/python.exe -c "from pathlib import Path; from secrets import token_urlsafe; Path('.tools/demo-password.txt').write_text(token_urlsafe(24), encoding='ascii')"
}
$env:BHASHA_DEMO_PASSWORD = (Get-Content -Raw -LiteralPath .tools/demo-password.txt).Trim()
& ./.venv/Scripts/python.exe scripts/seed_firestore.py --dry-run
& ./.venv/Scripts/python.exe scripts/seed_auth_users.py --dry-run
& ./.venv/Scripts/python.exe scripts/seed_firestore.py
& ./.venv/Scripts/python.exe scripts/seed_auth_users.py
$env:BHASHA_RUN_EMULATOR_TESTS = '1'
& ./.venv/Scripts/python.exe -m pytest -q
```

| Demo role | Email | Auth UID |
| --- | --- | --- |
| Technician | `emp-001@bhashakarya.example` | `demo-a-01` |
| Supervisor | `emp-004@bhashakarya.example` | `demo-a-04` |
| Administrator | `emp-005@bhashakarya.example` | `demo-a-05` |

The password is in the ignored workspace file `.tools/demo-password.txt` if you used the commands above. The emulator UI displays the accounts when enabled. For a local login check before the React app exists, run this Auth REST call. Its output is the UID.

```powershell
$payload = @{email='emp-001@bhashakarya.example'; password=$env:BHASHA_DEMO_PASSWORD; returnSecureToken=$true} | ConvertTo-Json
$result = Invoke-RestMethod -Method Post -ContentType 'application/json' -Body $payload -Uri 'http://127.0.0.1:9099/identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=demo-emulator-key'
$result.localId
```

Both seed commands validate the fixtures and require explicitly configured loopback endpoints and the demo ID. The Firestore importer inserts missing IDs using create-only batch writes, verifies new values, reports changed existing rows, and preserves existing fixture IDs and runtime additions. The Auth importer verifies the existing UID, email and enabled state and preserves existing passwords. Firestore rules deny direct client reads and writes. Emulator admin access and the future Firebase Admin SDK bypass client rules, so business authorization belongs in FastAPI. Keep emulator-issued tokens confined to local testing.

## Export, restore and reset

Export from a second terminal while the emulators run. Choose a new directory under `emulator-data/` to preserve existing snapshots.

```powershell
& ./scripts/firebase_local.ps1 -Mode export -ExportPath emulator-data/local-snapshot
```

After stopping your emulator process with Ctrl+C, restore from that export.

```powershell
& ./scripts/firebase_local.ps1 -ImportPath emulator-data/local-snapshot
```

For a deliberate reset, export any data you want to retain and stop your emulator process. Run `& ./scripts/firebase_local.ps1 -ConfirmFresh` and repeat the seed commands. This starts a new empty in-memory session and keeps saved export directories. Seed scripts have no destructive reset switch. Treat snapshots as private local artifacts because they contain Auth data.

The P003 verification snapshot is `emulator-data/p002-p003-verified` on the workstation where the tests ran. The fallback restored the snapshot and verified the documents and users before checking repeat seeding.

## FastAPI backend

Start both seeded emulators, then run the API from the repository root.

```powershell
& ./.venv/Scripts/python.exe -m pip install -r requirements-local.txt -r backend/requirements.txt
. ./scripts/demo_env.ps1
& ./.venv/Scripts/python.exe -m backend.app
```

Swagger is at `http://127.0.0.1:8000/docs`. `/health` reports the process and `/ready` checks Firestore, Auth and the knowledge directory. Startup preserves existing emulator records. Process environment values override the optional repository `.env`. Configure browser origins with a comma-separated `FRONTEND_ORIGINS` or a single `FRONTEND_URL`.

To authorize Swagger, use the Auth sign-in call above, then paste `$result.idToken` under **Authorize**. POST action commands need a UUID in `Idempotency-Key`. Use a new UUID for each distinct proposal or transition and reuse it when retrying that request.

Availability uses real UTC and a default 72-hour validity window. The fixture observations use a fixed historical timestamp. Older observations correctly return unknown. Tests inject the fixture clock to replay those scenarios without rewriting stored observations.

```powershell
. ./scripts/demo_env.ps1
$env:BHASHA_DEMO_PASSWORD = (Get-Content -Raw -LiteralPath .tools/demo-password.txt).Trim()
$env:BHASHA_RUN_EMULATOR_TESTS = '1'
$env:BHASHA_RUN_BACKEND_EMULATOR_TESTS = '1'
& ./.venv/Scripts/python.exe -m pytest -q
```

Backend emulator tests use a unique named database and clear its documents on teardown. The tests reuse demo Auth accounts and preserve the seeded default database. The Dockerfile expects the repository root as its build context and the same loopback emulator topology at runtime.
