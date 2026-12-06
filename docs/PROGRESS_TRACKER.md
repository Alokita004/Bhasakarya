# Progress tracker

Last updated 2026-12-02.

P001 is complete. The official feedback reference is empty, so the listed P001 priorities and deck drove the design.

Status vocabulary is `NOT STARTED`, `IN PROGRESS`, `IMPLEMENTED`, `TESTED`, `BLOCKED`, and `NOT VERIFIED`. Phase 1 entries refer to architecture and repository artifacts.

## P001 acceptance checklist

| Task | Status | Deliverable and verification | Remaining dependency |
| --- | --- | --- | --- |
| P001-01 Workspace and references | TESTED | Inspected workspace and prerequisites, initialized workspace Git, extracted deck text, reviewed all 12 rendered slides and opened the UI reference. Recorded the empty feedback file and checked reference hashes. | Feedback content when available. |
| P001-02 Monorepo layout | TESTED | Created the listed directories and checked Git-visible placeholders. | None. |
| P001-03 Project docs | TESTED | Added permanent instructions, README and all named design documents. Verified file inventory, internal links and diagram fences. | None. |
| P001-04 Firestore schema | IMPLEMENTED | Reviewed collection IDs, references, reservation invariants and lifecycle rules. | Runtime validation in P002–P005. |
| P001-05 API architecture | IMPLEMENTED | Reviewed request/response, identity, confirmation, approval, error and voice contracts against schema and security rules. | Runtime validation in P004–P009. |
| P001-06 Environment and security | TESTED | Checked local defaults, blank cloud fields and representative ignore patterns. Reviewed provider selection and security policies. | Enforce runtime fail-closed configuration in P003–P004. |
| P001-07 Permanent instructions | IMPLEMENTED | [AGENTS.md](../AGENTS.md) defines local/cloud guardrails, required checks and phase discipline. | None. |
| P001-08 Prompt archive | TESTED | [Prompt.md](../Prompt.md) includes the byte-for-byte P001 attachment, execution result and 11 index entries. | Future prompt bodies must be supplied before execution. |
| P001-09 Progress tracking | IMPLEMENTED | Phase 1 checklist and outcome are recorded here. | Continue updating after each authorized phase. |

## Future phases

| Scope | Status | Dependency |
| --- | --- | --- |
| P002 Local synthetic datasets and versioned knowledge | TESTED | Completed fixture and document validation. |
| P003 Firebase emulators, Auth personas and seeding | TESTED | Core verification passed using the official Firestore component fallback. Standard Firebase artifact delivery and UI launch remain blocked. |
| P004 FastAPI foundation | TESTED | Local API, SDK connections and Firebase token verification. Container execution is unverified. |
| P005 Enterprise business services | TESTED | Confirmed workflows tested against the Firestore Emulator with real Auth tokens. |
| P006–P007 Frontend and integration | TESTED | [Local verification](#p006-and-p007-verification). |
| P008 Local mock voice orchestration | NOT STARTED | Local runtime. |
| P008.1 Gemini Developer API connectivity | TESTED | Auth, model, Live audio, two-way transcription and read-only tool round-trip passed. Interruption and comparative language checks remain open. [Connectivity report](GEMINI_CONNECTIVITY_REPORT.md) |
| P008.2 Enterprise text agent | TESTED | Real Gemini tools and isolated emulator regressions passed. [Implementation report](P008_2_IMPLEMENTATION_REPORT.md) |
| P008.3 Native browser audio integration | TESTED | Real Gemini push-to-talk and browser playback verified with a synthetic microphone. [Voice report](P008_3_VOICE_REPORT.md) |
| P009 Local workflow tests | NOT STARTED | Implemented local runtime. |
| P009 Cloud and native-audio tests | BLOCKED | Live providers and authorized test environment. |
| P010 Google Cloud integration | BLOCKED | Cloud billing/setup and authorization. |
| P011 Deployment | BLOCKED | Cloud integration and authorization. |
| P011 Submission preparation | NOT STARTED | Verified demo and timing evidence. |
| Real plant baselines and production connectors | NOT VERIFIED | Authorized access and real observations. |

## Artifact inventory

Created root files `AGENTS.md`, `README.md`, `.env.example` and `.gitignore`. Populated existing `Prompt.md`.

Created all 13 files in `docs/`: `PRODUCT_REQUIREMENTS.md`, `ARCHITECTURE.md`, `DEVELOPMENT_ROADMAP.md`, `DATABASE_SCHEMA.md`, `API_CONTRACT.md`, `UI_DESIGN_SYSTEM.md`, `GCP_INTEGRATION_PLAN.md`, `TEST_PLAN.md`, `PROGRESS_TRACKER.md`, `SECURITY_MODEL.md`, `LOCAL_SETUP.md`, `ARCHITECTURE_DECISIONS.md`, and `DATASET_GUIDE.md`.

Created one empty `.gitkeep` in each of these 22 directories:

```text
frontend
backend/app/api
backend/app/agents
backend/app/services
backend/app/db
backend/app/providers
backend/app/security
backend/app/models
backend/app/ws
backend/tests
datasets/firestore
datasets/historical
datasets/knowledge/manuals
datasets/knowledge/sops
datasets/knowledge/policies
datasets/knowledge/tickets
datasets/manifests
datasets/schemas
scripts
infrastructure
tests/integration
tests/e2e
```

Git was initialized on `main` at the workspace root, which had previously inherited a repository rooted above it. References and the original empty `.vscode` directory were preserved.

## Verification

Artifact checks passed for 18 deliverable files, local Markdown links, four Mermaid diagram fences, 17 required Firestore collections, required API routes, local mode defaults, 22 Git-visible placeholders and all three reference hashes. Confirmed the repository root and empty initial `main` branch. `git check-ignore` confirmed representative local configuration, credentials and venv entries are ignored and the environment template is visible. Reviewed authorization and approval, action transitions, receipt semantics, correction and inventory concurrency across design documents. Diagram rendering and application behavior remain unverified. See [prerequisites](LOCAL_SETUP.md) for verified versions and missing tools.

## P002 acceptance checklist

| Criterion | Status | Evidence |
| --- | --- | --- |
| Phase 1 contract and reference review | TESTED | Re-read the design contracts, P001 archive and PDF text. All three original reference checksums match. The feedback file is empty. |
| Fixture counts and integrity | TESTED | Generated 958 documents across 18 collections. Schema, IDs, references, scope, dates, stock equations, reservation totals and Auth UID metadata passed. |
| Reproducible generation | TESTED | Test regenerated into a separate directory and compared the per-file SHA-256 release manifest. Rerun matched and a conflicting existing file was preserved by default. |
| Knowledge and exports | TESTED | 10 SOPs, five policies and five manuals have canonical Markdown and searchable one-page PDFs. Verified PDF text extraction and rendered all 20 pages for layout review. Historical ticket JSON, CSV and 100 searchable ticket Markdown sources agree. |
| Provenance and scenario preconditions | TESTED | Manifest documents all fixture paths, versions, access roles and checksums. All 23 scenario facts passed. The four public source references are link-only. |
| Automated fixture tests | TESTED | 35 offline tests cover fixture counts and reproducibility, corruption, referential integrity, inventory, schema and security settings. |

See the complete [collection counts](../datasets/manifests/validation.json), [knowledge document list](../datasets/manifests/knowledge.json), [scenario inputs and future outcomes](../datasets/manifests/scenarios.json), [public source registry](../datasets/manifests/public_sources.json) and [release manifest](../datasets/manifests/release.json).

P002 added the planned Bhasha Live, Bhasha Action, Live Agent Activity, Bhasha Vision, Bhasha Memory and daily highlight boundaries to the relevant product and architecture docs. The MVP covers Live, Action and Activity. Vision, Memory and the highlight remain future extensions. The seed adds `supplier_parts` and descriptive fields while preserving Phase 1 document identifiers, role values, collection contracts and computed stock semantics.

## P003 acceptance checklist

| Criterion | Status | Evidence |
| --- | --- | --- |
| Firebase configuration and Windows setup | TESTED | Demo project and loopback bindings in `firebase.json`, deny-all client rules, index declarations, local environment template, pinned Python and npm dependencies and startup wrapper. |
| Firestore and Auth startup | TESTED | Firebase CLI 15.36.0 launched Auth on port 9099, Firestore on 8080 and the Hub on 4400 using the Google Cloud SDK Firestore 1.23.0 component and Temurin 25.0.5.1. |
| Firestore seed and read-back | TESTED | Created 958 documents and verified every new payload across all 18 collections. Read back the three anchor inventory cases from Firestore. |
| Auth seed and sign-in | TESTED | Created 15 accounts and matched every UID and email to its fixture. Verified technician, supervisor and administrator sign-ins, an intentionally disabled account and local token validation. |
| Repeat seeding and local access guards | TESTED | Repeat bootstrapping created zero new records and accounts. Temporary business records survived re-seeding, and duplicate document creation failed. Public and emulator-token clients could neither read nor write business records. Unsafe config tests passed. |
| Export and restore | TESTED | Exported both services to ignored `emulator-data/p002-p003-verified/`, restarted from it, and passed all 44 tests again. Read-back and login checks ran before the repeat seed checks. |
| Standard Firebase Firestore 1.22.0 download and UI startup | BLOCKED | Official storage endpoint reset or timed out. The verified fallback runs without Emulator UI. |
| Business services, application behavior and deployed cloud integrations | NOT VERIFIED | Future phases. The smoke tests exercise the fixture data and local emulator operations. |

**Automated result.** `44 passed` after initial seeding and `44 passed` after restoring the snapshot. Each run includes 35 offline cases and nine live tests.

**Tooling.** Python 3.11.5 via Anaconda, Node.js 22.16.0, npm 10.9.2 and Git 2.41.0.windows.1 were available. Installed Firebase CLI 15.36.0, the pinned Python environment and checksum-verified portable Java runtimes under the workspace. Java 19 remains the default system version. The standard wrapper uses the local Temurin 21.0.13.1 JDK. The fallback uses Temurin 25.0.5.1.

**Recovered setup errors.** Sandbox package installation restrictions required approved workspace-local downloads. Sandbox Node could not spawn Java. Outside the sandbox, Firebase’s artifact downloads reset or timed out. The checked Google Cloud SDK component and portable Java 25 restored both services. A backup request from the sandbox was proxied away from loopback. Export completed after both Firebase processes ran with permitted direct loopback access.

## Commands and artifact inventory

Representative executed commands from the workspace root are listed below. [Windows setup, demo logins and snapshot instructions](LOCAL_SETUP.md)

```powershell
& "$env:USERPROFILE/anaconda3/python.exe" -m venv .venv
& ./.venv/Scripts/python.exe -m pip install -r requirements-local.txt
npm install --save-dev --save-exact firebase-tools@15.36.0 --cache ./.tools/npm-cache --no-audit --no-fund
& ./scripts/firebase_local.ps1 -Mode version
& ./.venv/Scripts/python.exe scripts/run_dataset_pipeline.py
& ./.venv/Scripts/python.exe scripts/run_dataset_pipeline.py --overwrite
& ./.venv/Scripts/python.exe scripts/validate_dataset.py --report
& ./.venv/Scripts/python.exe scripts/dataset_summary.py
. ./scripts/demo_env.ps1
& ./.venv/Scripts/python.exe scripts/seed_firestore.py --dry-run
& ./.venv/Scripts/python.exe scripts/seed_auth_users.py --dry-run
& ./scripts/firebase_local.ps1 -UseFirestoreFallback -ConfirmFresh
& ./.venv/Scripts/python.exe scripts/seed_firestore.py
& ./.venv/Scripts/python.exe scripts/seed_auth_users.py
$env:BHASHA_RUN_EMULATOR_TESTS = '1'
& ./.venv/Scripts/python.exe -m pytest -q
& ./scripts/firebase_local.ps1 -Mode export -ExportPath emulator-data/p002-p003-verified
& ./scripts/firebase_local.ps1 -UseFirestoreFallback -ImportPath emulator-data/p002-p003-verified
& ./.venv/Scripts/python.exe -m pytest -q
```

- New root files are `.firebaserc`, `firebase.json`, `firestore.rules`, `firestore.indexes.json`, `package.json`, `package-lock.json`, `requirements-local.txt` and `pytest.ini`.
- New scripts in `scripts/` are `dataset_common.py`, `dataset_schema.py`, `generate_dataset.py`, `generate_knowledge_documents.py`, `scenario_fixtures.py`, `validate_dataset.py`, `run_dataset_pipeline.py`, `dataset_summary.py`, `local_emulators.py`, `seed_firestore.py`, `seed_auth_users.py`, `demo_env.ps1` and `firebase_local.ps1`.
- New tests are `tests/test_dataset.py`, `tests/test_local_config.py` and `tests/integration/test_firebase_emulators.py`.
- The 166 new dataset artifacts comprise 18 Firestore JSON files, two history exports, 140 Markdown/PDF files, five manifests, and one JSON Schema. The [release manifest](../datasets/manifests/release.json) enumerates the generated source files by path.
- Updated `.env.example`, `.gitignore`, `Prompt.md`, `README.md`, and `docs/{PRODUCT_REQUIREMENTS,ARCHITECTURE,ARCHITECTURE_DECISIONS,API_CONTRACT,DATABASE_SCHEMA,DEVELOPMENT_ROADMAP,TEST_PLAN,DATASET_GUIDE,GCP_INTEGRATION_PLAN,LOCAL_SETUP,PROGRESS_TRACKER}.md`.

Git remains on uncommitted `main`. The workspace has 190 new deliverable files and 15 updated Phase 1 files. Final checks passed for all 233 Git-visible files, 62 local documentation links, the original reference hashes and the restored loopback listeners. Git ignores local credentials, dependency caches, diagnostic logs and emulator snapshots.

## P004 and P005 verification

The supplied P004/P005 attachment ends after “Allow remote” in Section 10. The implementation follows the existing API, schema, architecture and security contracts for the remaining business-service scope. [Archived source](../Prompt.md)

| Check | Status | Evidence |
| --- | --- | --- |
| Configuration, startup and readiness | TESTED | Loopback-only typed settings, existing SDK emulator connections, separate liveness and readiness checks, sanitized errors, explicit origins and request IDs. Running `/health`, `/ready`, `/docs` and `/openapi.json` returned 200. The readiness negative test returned 503 for an unavailable repository. |
| Identity and scope | TESTED | Real local Firebase ID tokens, active Firestore employee profiles, plant and ownership checks, and supervisor-only reviews. Cross-plant and cross-owner resource requests are concealed. |
| Operational reads | TESTED | Equipment and history, inventory, dashboard, resource lists, audit, and activity are exposed through the versioned contract. The running API returned authorized C-07 records and four local citations for “conveyor overheating.” |
| Deterministic decisions | TESTED | Local reserve, remote transfer, split transfer, procurement, compatible substitution and stale inventory tested against seeded data in an isolated database. |
| Business writes and recovery | TESTED | Explicit confirmation, scoped supervisor approval and rejection, cancellation, expiry, context correction, persisted receipts, idempotent retry and transactional audit. One reservation committed in a two-request race. Changed stock blocked approval of a pending transfer. |
| Voice context and tool boundary | TESTED | Context revision guard is used by action mutations. The server-side agent adapter exposes reads and proposal creation. Audio transport and live model integration remain future work. |
| Docker and cloud providers | NOT VERIFIED | Docker CLI was installed but the Docker engine pipe was unavailable. The Dockerfile is present. Cloud startup is gated, including cloud configurations with emulator settings. |

Combined verification returned `61 passed`. Starlette's test client emitted one AnyIO deprecation warning. The Phase 2/3 fixture and emulator tests were included. Python package checks passed after aligning the shared `typing-extensions` pin. The backend and both emulators were left running locally.

```powershell
& ./.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
. ./scripts/demo_env.ps1
& ./.venv/Scripts/python.exe -m backend.app
```

See [local setup](LOCAL_SETUP.md#fastapi-backend) for the combined test command and Swagger procedure. The original dataset and reference files were preserved. The backend uses the existing app directories and adds the API, configuration, storage, identity, action, inventory, knowledge, session and agent modules, a Dockerfile, dependency manifest and integration tests. Git remains uncommitted on `main`.

## P006 and P007 verification

Verified on 2026-12-02 using the seeded Firebase Auth and Firestore emulators, FastAPI, Vite and installed Microsoft Edge. All nine original HTML/PNG pairs and the Stitch design document matched the supplied ZIP byte-for-byte. The React app adds Settings and uses scoped backend records, real proposal and review actions, and empty states where evidence is unavailable.

| Command or check | Result |
| --- | --- |
| `npm ci --prefer-offline --cache ../.tools/npm-cache --no-audit --no-fund` from `frontend/` | Clean install passed. |
| `npm --prefix frontend run api:types` | Generated typed paths from live local FastAPI OpenAPI. |
| `npm --prefix frontend run typecheck`, `npm --prefix frontend run lint`, `npm --prefix frontend run build` | Passed. |
| `npm --prefix frontend test` | 4 unit and component tests passed. |
| `./.venv/Scripts/python.exe -m pytest -q` with both emulator test flags enabled | 63 tests passed with one upstream AnyIO deprecation warning. |
| `npm --prefix frontend run e2e` | 5 browser scenarios passed. Covered emulator sign-in and supervisor gates, dashboard and inventory, work-order receipts, cancellation and reservation, transfer and procurement approval and rejection, citations, stale action invalidation, service failure, theme persistence and mobile navigation. |
| Isolated interactive startup from the integration guide | Vite login and FastAPI readiness returned 200. An authenticated inventory read for Plant A returned fresh synthetic stock and accepted the frontend origin. |
| Visual and data checks | Compared nine rendered desktop screens with their Stitch PNGs. Reviewed mobile Inventory and light Settings. Verified that the default Firestore database still contains 958 records across 18 collections after isolated E2E runs. |

The E2E run uses a separate named database and test-relative stock observation timestamps. In the regular demo database, old fixture observations remain stale and the backend can refuse stock-dependent actions. The startup guide documents an interactive demo that uses the same isolation and fresh synthetic stock. The browser suite simulated denied microphone permission. Physical audio capture, streaming voice, SSO, cloud integrations and deployment remain unverified or unavailable. The Firestore fallback has no Firebase Emulator UI at port 4000.

The next phase is P008. See the [implementation report](FRONTEND_IMPLEMENTATION_REPORT.md) and [Windows startup instructions](FRONTEND_INTEGRATION_GUIDE.md).

## AUDIT-001 verification

On 2026-12-02 the local P001–P007 re-audit verified 14 of the 15 named workflows. WOW Moment remains incomplete because the app lacks verified workflow instrumentation. The full roadmap acceptance ledger records 49 of 63 requirements implemented (77.8%) and 48 of 63 verified (76.2%).

The dataset validator passed 958 records, 20 searchable PDFs and 23 scenario preconditions. The default emulator returned 958 records across 18 collections. All three requested Auth roles resolved through the running API. Frontend typecheck, lint and production build passed, as did 4 Vitest tests, 63 Python tests and the final 6 Edge browser scenarios. Stock, audit and authorization assertions used real local emulators with isolated test fixtures. See [exact commands and results](TEST_EXECUTION_REPORT.md) and the [workflow outcomes](E2E_WORKFLOW_AUDIT.md#workflow-outcomes).

The verdict is **CONDITIONALLY READY FOR P008**. The verified local text and transaction paths support the mock voice milestone. Native audio, timed workflow evidence, Google Cloud and deployment remain pending. The component fallback lacks Emulator UI, and Docker runtime verification is still open. [Readiness gate](P008_READINESS_REPORT.md)

## P008.1 Developer API connectivity

On 2026-12-03 installed `google-genai==2.8.0` in the project virtual environment and `pip check` passed with existing backend pins. Prepared a 16 kHz mono PCM16 synthetic speech WAV and ran the three standalone probes. Each exited 2 before contacting the Developer API because `GEMINI_API_KEY` was empty. Authentication, selected-model access, quota, billing, native audio, tool calls, transcription and latency remain unverified. [Commands and capability matrix](GEMINI_CONNECTIVITY_REPORT.md)

After the key was saved, `test_gemini_connection.py` and `test_gemini_live_audio.py --expect-heard ready` passed on `gemini-4-live`. `test_gemini_function_calling.py` passed after the function declaration explicitly selected blocking behavior. The smoke tests observed no quota or billing errors. The response WAV is local. Interruption and comparative Hindi/Hinglish tests remain open. The revised verdict is **CONDITIONALLY READY**. [Measured results](GEMINI_CONNECTIVITY_REPORT.md)

## P008.2 enterprise text agent

On 2026-12-03 verified `gemini-4-live` through the 13-tool server registry. The opt-in real provider suite passed one isolated Firestore/Firebase Auth test and skipped the in-memory variant. It covered versioned C-07 citations, three inventory cases, a draft, C-08 correction and approved substitution, and explicit cancellation with an approval refusal. The regular backend/emulator regression passed 67 cases with two opt-in Gemini variants skipped. Frontend typecheck, lint, build, four component tests and seven local Edge scenarios passed. [Commands, tested cases and limitations](P008_2_IMPLEMENTATION_REPORT.md)

**READY FOR P008.3.** Native browser audio, comparative voice language testing and acoustic interruption remain future work.

The separate opt-in Gemini Edge scenario passed against the real Developer API and an isolated named Firestore database. A C-07 query reached registered tools and the browser opened the returned authorized SOP. Post-run default fixture read-back contained all 958 expected records.

## P008.3 native audio

The opt-in Edge scenario streamed a synthetic microphone through the AudioWorklet and authenticated WebSocket to real Gemini. It verified equipment tool activity, both transcripts and the start of non-silent 24 kHz audio playback. The local gateway uses short-lived single-use tickets, typed PCM frames and a revision-bound confirmation guard. [Startup, commands and evidence](P008_3_VOICE_REPORT.md)

The hardened native scenario passed again. Local verification returned 69 Python passes, four component passes and seven default Edge passes. Two Python and two default Edge cases were skipped by their explicit real-Gemini flags. Physical microphone and speaker testing, hands-free use, acoustic interruption and comparative speech-language quality remain open.

## P008.4 voice-to-action workflows

On 2026-12-03, real Gemini speech prepared a C-07 work order through Edge and prepared reservation, transfer and procurement in isolated Firestore scenarios. The browser work order rendered an actual receipt, played a verified Gemini WAV and refreshed the Overview workflow card. Transfer and procurement required separate authorized supervisor approval.

The combined Python command recorded 71 passes and eight opt-in provider cases skipped. The local frontend checks passed four component cases, TypeScript, ESLint and the production build. Six default Edge scenarios passed in the main run and the outage scenario passed after its fix. Normal startup returned 200 for the app, Swagger, health and readiness. The original 958 fixture records remained present in all 18 expected collections. [Commands, per-layer results and open verification](VOICE_TO_ACTION_TEST_REPORT.md)

**READY FOR P008.5.** The [implementation report](P008_4_IMPLEMENTATION_REPORT.md) records the scoped architecture and acceptance. Physical audio devices and comparative Hindi/Hinglish coverage are still open. The next acoustic interruption phase awaits explicit instruction.

## P008.5 intelligent barge-in

On 2026-12-03, the live isolated gateway corrected C-07 to C-08, rejected stale confirmation, committed the SP-006 reservation after explicit confirmation, played back a verified Gemini acknowledgement and returned the receipt in the Overview data. The correction and invalidation shared one transaction. A sample measured 391 ms from corrected input end to the updated context, 1,250 ms to the corrected recommendation, and 94 ms for authenticated confirmation to return the committed receipt.

The final Python and emulator regression passed 77 cases with ten opt-in cases skipped. The real browser scenario passed with synthetic microphone audio and measured 80 ms from the first qualifying frame to playback stop. The selected model reported a real automatic-VAD interruption in a separate probe. **CONDITIONALLY READY FOR P009.** Physical-device and language coverage remain open. [Reproduction and test matrix](BARGE_IN_TEST_REPORT.md) · [Implementation and readiness](P008_5_IMPLEMENTATION_REPORT.md)

## P009 local release verification

2026-12-03. Re-ran the default Python, frontend and Edge suites, reproduced the live browser demo and measured 42 Gemini gateway synthetic trials plus 15 browser detector replays. A standalone probe observed native tool cancellation and continuation. Default fixture read-back matched 958 original record IDs. The demo is verified locally under its stated conditions. Broader multilingual and noisy reliability failed the sampled thresholds, and physical verification and plant baselines remain pending. **NOT READY FOR P010.** [Acceptance and evidence](P009_IMPLEMENTATION_REPORT.md) · [Commands and regression](FINAL_E2E_TEST_REPORT.md)

2026-12-04. The isolated real Gemini transfer acknowledgement passed after its sentence was shortened with strict transcript verification retained. The full voice retest had timed out at draft generation. Login, Swagger, health and readiness each returned HTTP 200 with the current isolated demo. [Final regression evidence](FINAL_E2E_TEST_REPORT.md)

## GitHub publication preparation

2026-12-05. Prepared the hackathon README, inspected three actual screenshots of the synthetic demo, tightened Git exclusions and archived the publication prompt. The frontend build and 11 frontend tests passed. The configured Python emulator regression passed 77 tests with 10 opt-in skips. Dataset validation, local API and Vite startup, README links, Mermaid rendering and redacted secret checks passed. The target is `Alokita004/BhashaKarya` on `main`. GitHub CLI browser sign-in and explicit publication approval remain pending. [Publication report](GITHUB_PUBLICATION_REPORT.md)

2026-12-05. Verified the authenticated GitHub account, created the owner-approved private repository and pushed `main`. GitHub reported the same initial commit as local Git, `d6b73b65ee87e896db4741b3952f1a2f49129cfa`. Public visibility, hosted services and the demo video remain pending. [Private repository](https://github.com/Alokita004/BhashaKarya)

2026-12-05. The owner selected the separately created public repository for the hackathon submission. GitHub verified its identity and public visibility. It contained no branches before publication. [Public repository](https://github.com/Alokita004/Bhasakarya)

## P010.1 cloud deployment readiness audit

2026-12-05 · **CONDITIONALLY READY FOR P010.2.** Read-only Google Cloud and Firebase checks verified the active project, billing linkage, ADC quota project and effective IAM access. The Firebase web app and Hosting site are registered. The site has no release, Auth configuration was not found, and Cloud Firestore is disabled. Vertex, managed search and other optional integrations remain outside the baseline. Gemini key project attribution is unavailable with the current API state.

`python -m pytest -q` returned 52 passed and 35 skipped with optional suites disabled. `npm --prefix frontend test` passed 11 tests and `npm --prefix frontend run build` succeeded. Redacted Git history and root debug-log scans found no leaks. No provisioning, deployment, IAM changes or Git push occurred. Before P010.2, obtain explicit authorization for Firestore enablement, region selection if creation is needed, and managed Auth initialization. [Audit](P010_1_IMPLEMENTATION_REPORT.md) · [Deployment plan](GCP_DEPLOYMENT_PLAN.md)

## P010.2 managed data and authentication

2026-12-05 · **READY FOR P010.7.** Enabled Firestore in `bhashakarya-hackathon`, verified the empty inventory and created Standard Native `(default)` in Mumbai with deletion protection. Firebase CLI enabled email/password, the Auth API reported `IDENTITY_PLATFORM`, and the signup configuration flag was set. No separate product upgrade command, billing change or IAM binding was issued. All 10 reviewed indexes reached ready.

The managed seed created and verified 958 synthetic documents. Its repeat created zero and preserved recorded state. Cloud tests verified ADC data access, three role logins and UID mappings, incorrect-password rejection, unlisted-user denial, role and plant authorization, C-07 and C-08 fixture inventory, and direct Firestore rules denial. The original emulator regression returned 88 passed and 10 skipped. All 11 frontend tests and the production build passed. No Cloud Run, Firebase Hosting or GitHub push was performed. [P010.2 report](P010_2_IMPLEMENTATION_REPORT.md)

## P010.7 runtime identity and secrets

2026-12-05 · **CONDITIONALLY READY FOR P011.1.** Enabled IAM and Secret Manager, created the keyless `bhashakarya-backend` service account, verified its default-database Firestore condition and single-permission Firebase Auth role, and scoped access to the pinned Gemini secret version 1. An operator readback matched the original key in memory. Key ownership and billing were unresolved, and the runtime must be tested with its attached Cloud Run identity.

Fresh-address public signup returned HTTP 400 `ADMIN_ONLY_OPERATION` with no new user. All three managed demo roles passed again. Local verification returned 92 Python passes with 10 opt-in skips, 11 frontend passes, a successful build and one passing live Edge correction/WOW scenario against isolated local emulators. No deployment, billing upgrade or Git push occurred. [P010.7 report](P010_7_IMPLEMENTATION_REPORT.md)

## P011.1 private Cloud Run backend

2026-12-06 · **CONDITIONALLY READY FOR P011.2.** Built the allowlisted Linux image locally and pushed to Mumbai Artifact Registry. Deployed private revision `bhashakarya-api-00001-l8z` with the keyless runtime identity and pinned Gemini secret version 1 in explicit mock mode. Authenticated Cloud Run smoke checks passed managed Firestore reads and isolated writes, Firebase Auth for all three roles, role and plant enforcement, cited retrieval, mock events, idempotency, context recovery and stale-draft invalidation. IAM denied unsigned access, the mock voice gate denied WSS and no demo inventory changed.

Local regression returned 92 Python passes with 10 opt-in skips, 11 frontend passes and a successful build. Firebase Hosting, public invocation and paid Gemini usage remain approval gates. Key and billing-project attribution remain unresolved. [P011.1 report](P011_1_IMPLEMENTATION_REPORT.md)

## P011.2 secure Firebase Hosting deployment

2026-12-06 · **CONDITIONALLY READY FOR BASELINE CLOUD E2E.** Firebase Hosting release `1796522711873000` is live at `https://bhashakarya-hackathon.web.app`. Cloud Run revision `bhashakarya-api-00003-4q6` serves 100% traffic and requires verified Firebase employee access for protected routes. The service runs the mock provider with managed Firestore and Firebase Auth. Preflight and public smoke passed. The isolated C-07 to C-08 correction invalidated the prior draft, denied stale confirmation, exposed its persisted audit event and preserved the baseline stock.

`python -m pytest -q tests backend/tests` with local Firebase integration and backend emulator flags returned 98 passes and 10 opt-in skips. `npm test` returned 11 passes. The locked production build, 14-asset Gitleaks scan, pending-file Gitleaks scan and hosted Edge suite passed. The three Edge tests verified each demo role and the technician mock workflow. Native WSS rejects unauthenticated upgrades and remains closed in mock mode. Real voice, a timed native-audio WOW result, Gemini billing attribution and shared voice state verification remain open. [P011.2 report](P011_2_IMPLEMENTATION_REPORT.md)

The `NOT_FOUND` follow-up verified the same live release and revision. Cloud Run's root and disabled API docs returned the expected 404. Firebase Hosting deep links returned 200, and `python scripts/verify_cloud_run.py --project bhashakarya-hackathon --public --read-only` verified the supported API routes with existing accounts. `python scripts/verify_hosted_browser.py --grep procurement` passed its authenticated deep-link regression in Edge. Deployment was already complete. [Route investigation](P011_2_IMPLEMENTATION_REPORT.md#follow-up-on-not_found)

## P011.2.1 Gemini attribution and shared voice admission

The local credential matched the owner-provided suffix and pinned Secret Manager version 1. `gemini-4-live` metadata returned HTTP 200 and advertised bidirectional generation. Google publishes 65,000 Free-tier input tokens per minute for the model. Project-specific quota and owner access remain to be checked in AI Studio. Shared Firestore ticket claims and connection leases were implemented locally. `python -m pytest -q tests backend/tests` with the local Firebase flags returned 100 passes and 10 real-provider skips. The public mock revision still serves all traffic. Live activation and managed multi-instance verification remain pending separate approval. [P011.2.1 evidence and activation checklist](P011_2_1_VOICE_VERIFICATION.md)

## P011.2.2 controlled real Gemini Live cloud activation

2026-12-06 · **GEMINI LIVE ACTIVATION BLOCKED.** Deployed shared admission in mock, then verified single-use claims, Firebase UID binding, lease renewal and recovery on managed Firestore. Hosting release `1796525441941000` supports authenticated voice. The bounded live revision delivered actual English and hosted Hinglish audio. The signature test produced C-07 citations and a draft across its two runs, but failed to advance to C-08 and produced no receipt. All five upstream attempts were consumed, with zero remaining for a live recording. Restored 100% traffic to mock revision `bhashakarya-api-00006-naw`, removed temporary routes, and verified five units of baseline SP-006 stock. Python regression returned 100 passes and 10 real-provider skips, frontend regression returned 11 passes, and the scanned cloud build passed. [P011.2.2 report](P011_2_2_IMPLEMENTATION_REPORT.md) · [Cloud E2E evidence](CLOUD_E2E_TEST_REPORT.md)

## P011.2.3 correction recovery

2026-12-06 · Reproduced and corrected a provider event-ordering defect that could reject an otherwise valid correction before its transcript arrived. The original cloud trace ended at C-07 revision 0 and did not capture raw provider ordering. Full local mock and Firebase regression returned 105 passes and 10 live opt-in skips. Vitest returned 11 passes. The frontend build and credential scans passed. The zero-traffic hosted correction probe passed interruption, delayed transcript, C-08 revision 1, stale confirmation, reconnect, and idempotent confirmation with a synthetic work-order receipt. Stock stayed at five. Public revision `bhashakarya-api-00020-bub` runs in mock mode. No Gemini attempts were consumed, and a bounded three-attempt live retest requires separate approval. [Recovery report](P011_2_3_RECOVERY_REPORT.md)

## Final release P011.2.4, P011.3 and P011.4

2026-12-06 · **CONDITIONALLY READY FOR HACKATHON SUBMISSION.** Cloud Run revision `bhashakarya-api-00024-gug` serves bounded `gemini-4-live` to the enrolled Technician. The first test opened an upstream connection but timed out before a correction or draft. The second returned native English audio with three citations. Authenticated source and public smoke checks passed without further inference. Two attempts were used. The third is locked for the operator's recording. The prior managed mock C-08 work order and idempotent receipt remain verified. The provided recording sequence uses one native turn and an explicitly labeled manual correction. [Final release report](FINAL_RELEASE_REPORT.md) · [Recording script](FINAL_DEMO_SCRIPT.md) · [Submission text](HACKATHON_SUBMISSION.md)

## Judge voice allowance

2026-12-06 · **JUDGE ACCESS READY.** `python -m pytest -q` returned 79 passes and 37 opt-in skips. The scanned image reached Cloud Run revision `bhashakarya-api-00027-lej` at 100% after authenticated judge scope, WebSocket admission and one-session verification. The hosted Edge judge check played native Gemini PCM and returned a cited SOP from one synthetic English utterance. The persistent judge ledger reads one attempt used and 19 remaining at verification. The separate recording ledger reads two attempts used with the third locked. The three-minute ceiling and operator recording priority remain enforced. Physical microphone performance and the fully live correction-to-receipt path remain unverified. [Final release report](FINAL_RELEASE_REPORT.md#judge-voice-verification) · [Judge sign-in](../README.md#judge-sign-in)
