# Frontend integration guide

## Windows startup

Run each service in its own PowerShell terminal at the repository root. Use the [Firebase setup guide](LOCAL_SETUP.md) if the local snapshot or dependencies are missing.

```powershell
& ./scripts/firebase_local.ps1 -UseFirestoreFallback -ImportPath emulator-data/p002-p003-verified
```

```powershell
. ./scripts/demo_env.ps1
$env:FRONTEND_ORIGINS = 'http://127.0.0.1:5173,http://localhost:5173'
& ./.venv/Scripts/python.exe -m backend.app
```

```powershell
npm --prefix frontend ci
npm --prefix frontend run dev
```

Open [the frontend](http://127.0.0.1:5173) or [Swagger](http://127.0.0.1:8000/docs). The regular Firebase Emulator UI uses port 4000. The validated Firestore fallback runs its services and Hub without that UI. Stop each owned terminal with Ctrl+C.

| Demo account | Email |
| --- | --- |
| Technician | `emp-001@bhashakarya.example` |
| Supervisor | `emp-004@bhashakarya.example` |
| Administrator | `emp-005@bhashakarya.example` |

The password is stored locally in the ignored file `.tools/demo-password.txt`. Account buttons populate only the email field. The Firebase Emulator performs sign-in and FastAPI resolves the employee's role and plants.

## Interactive demo with fresh synthetic stock

The main snapshot intentionally retains its original observation timestamps. To demonstrate stock reservation, transfer and procurement with recent observations, keep the seeded emulators running and open two more PowerShell terminals at the repository root. The first command creates a temporary synthetic database for the demo. Its inventory timestamps are relative to startup.

```powershell
. ./scripts/demo_env.ps1
$env:NO_PROXY = '127.0.0.1,localhost'
& ./.venv/Scripts/python.exe ./scripts/frontend_e2e_api.py
```

```powershell
$env:VITE_BACKEND_URL = 'http://127.0.0.1:8001'
& ./frontend/node_modules/.bin/vite.cmd frontend --port 5174 --strictPort
```

Open [the isolated demo](http://127.0.0.1:5174). Sign in as the technician to prepare and confirm requests, then use the supervisor account to review them. Stop the demo with Ctrl+C in both terminals. The API clears the temporary records on graceful shutdown. These ports are also used by Playwright, so stop the demo before starting the browser suite.

## Interfaces

The browser centralizes REST requests in `frontend/src/services/api.ts` and uses generated OpenAPI types. The client attaches Firebase ID tokens, retries once after a token refresh on 401, and renders backend errors. The frontend uses no Firestore SDK for business data. Reload the schema after backend changes.

```powershell
npm --prefix frontend run api:types
```

The approved local variables are in `frontend/.env.example`. Local mode requires the demo Firebase project and loopback endpoints. With the default mock provider, Bhasha Live offers a local meter and typed lookup. Configure the backend with `AGENT_PROVIDER=gemini_live` for authenticated push-to-talk. The backend context revision governs correction and stale actions. [Native audio startup](P008_3_VOICE_REPORT.md#start-the-actual-voice-application)

## Checks

```powershell
npm --prefix frontend run typecheck
npm --prefix frontend run lint
npm --prefix frontend test
npm --prefix frontend run build
npm --prefix frontend run e2e
```

The E2E command uses installed Microsoft Edge by default. Set `BK_PLAYWRIGHT_CHANNEL=chrome` to use installed Chrome. Keep Auth and Firestore running. The runner starts an isolated API on 8001 and preview on 5174, and uses a separate synthetic named database with test-relative stock observation times. It leaves the default Firestore dataset untouched.

```powershell
. ./scripts/demo_env.ps1
$env:BHASHA_DEMO_PASSWORD = (Get-Content -Raw -LiteralPath .tools/demo-password.txt).Trim()
$env:BHASHA_RUN_EMULATOR_TESTS = '1'
$env:BHASHA_RUN_BACKEND_EMULATOR_TESTS = '1'
& ./.venv/Scripts/python.exe -m pytest -q
```
