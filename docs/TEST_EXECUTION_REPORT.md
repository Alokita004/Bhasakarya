# AUDIT-001 test execution report

Run date 2026-12-02 on Windows PowerShell using the checked-in local configuration and installed Microsoft Edge. All HTTP checks used loopback. Audit test mutations used isolated Firestore fixtures, aside from the repository's existing namespaced temporary emulator test records, which the tests clean up.

## Service verification

| Service | Address | Observation |
| --- | --- | --- |
| React and Vite | `127.0.0.1:5173` | Started normally. `/login` returned 200. |
| FastAPI | `127.0.0.1:8000` | Started normally. `/health`, `/ready`, `/docs` and `/openapi.json` returned 200. The schema included 33 paths and 37 component schemas. |
| Firestore Emulator | `127.0.0.1:8080` | Already running. Default Firestore read-back returned 958 records. |
| Firebase Auth Emulator | `127.0.0.1:9099` | Already running. Three seeded Auth personas mapped to verified API profiles. |
| Emulator Hub | `127.0.0.1:4400` | `/emulators` returned 200. |
| Firebase Emulator UI | `127.0.0.1:4000` | Closed under the component fallback. |
| Isolated browser services | `127.0.0.1:5174` and `127.0.0.1:8001` | Playwright started and shut down its own servers. |

Explicit frontend CORS preflight returned 200 for `http://127.0.0.1:5173` and 400 for an unapproved origin. The Windows startup guide includes both the preserved default snapshot and the isolated interactive demo for stock-sensitive workflows. [Startup commands](FRONTEND_INTEGRATION_GUIDE.md)

## Commands and results

| Check | Command or method | Result |
| --- | --- | --- |
| Dataset | `./.venv/Scripts/python.exe scripts/validate_dataset.py` | 958 records, 20 searchable PDFs, 23 preconditions passed. |
| Python, including emulator integration | `./.venv/Scripts/python.exe -m pytest -q` with both emulator flags | 63 passed in 47.91 seconds. One upstream AnyIO deprecation warning. |
| Reservation receipt and audit follow-up | `./.venv/Scripts/python.exe -m pytest -q backend/tests/test_backend.py -k concurrent` with the backend emulator flag | 2 passed in 7.13 seconds, including the Firestore-backed race with a matching receipt and audit event. |
| TypeScript | `npm --prefix frontend run typecheck` | Passed. |
| Lint | `npm --prefix frontend run lint` | Passed. |
| Unit and component | `npm --prefix frontend test` | 4 passed. |
| Production build | `npm --prefix frontend run build` | Passed. |
| Browser and screenshots | `npm --prefix frontend run e2e` | Final run passed all 6 scenarios in 1.1 minutes. The initial expanded run had 5 passes and one dashboard selector failure, corrected after inspecting the rendered work-order row. |
| Credential boundary | Local scan of 254 Git-visible text files and two generated JavaScript bundles | Targeted key-pattern checks found zero matches. The local demo password was absent from both bundles. |
| Stitch integrity | Byte comparison of archive entries and extracted source files | All 19 matched. |

From the repository root, the Python and browser audit commands can be repeated after starting the emulators. Commands read the demo password locally without displaying it.

```powershell
. ./scripts/demo_env.ps1
$env:BHASHA_RUN_EMULATOR_TESTS = '1'
$env:BHASHA_RUN_BACKEND_EMULATOR_TESTS = '1'
$env:BHASHA_DEMO_PASSWORD = (Get-Content -Raw -LiteralPath .tools/demo-password.txt).Trim()
& ./.venv/Scripts/python.exe -m pytest -q
```

```powershell
$env:NO_PROXY = '127.0.0.1,localhost'
npm --prefix frontend run e2e
```

The suite generates local screenshots under `frontend/test-results/`, including Login, Overview, Bhasha Live, Inventory, Work Orders, Transfers, Procurement, Knowledge, Approvals, Settings, mobile Inventory and a committed receipt. The optional comparison contact sheet is under `.tools/audit-001-stitch-comparison.jpg`. These generated outputs stay outside Git.

Browser failure testing intercepted the dashboard request and exercised real retry after restoring transport. Backend readiness failure used a controlled test dependency. These checks leave the working emulators available to the application. Test elapsed times measure the checks and do not constitute business workflow timings.
