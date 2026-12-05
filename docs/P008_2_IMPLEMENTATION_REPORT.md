# P008.2 enterprise agent implementation and verification

**Verdict: READY FOR P008.3.** Real Gemini orchestration against isolated Firebase fixtures passed. Authentication, deterministic decision logic, revision checks, proposal creation, explicit confirmation and cancellation were exercised. Browser-native microphone streaming and playback belong to P008.3. Real overlapping speech remains a P008.5 check.

## P008.1 findings and follow-up

| Finding | Classification | P008.2 disposition |
| --- | --- | --- |
| Initially missing API key | Critical blocker, resolved | A saved key previously authenticated. P008.2 verified the configured `gemini-4-live` Developer API through actual registered tool calls. |
| Initial asynchronous tool call returned without an incorporated result | Critical blocker, resolved | Use documented `BLOCKING` declarations. P008.1 verified the returned phrase and P008.2 verified multiple connected tool workflows. |
| Language quality and accented shop-floor speech | Pending verification | English synthetic text and scoped tool behavior were exercised. Localized status text supports English, Hindi and Hinglish. Comparative voice quality remains pending. |
| Overlapping speech and interruption | Pending verification | C-07 to C-08 correction and stale result rejection were verified through REST. Acoustic interruption belongs to P008.5. |
| Developer API quotas, availability and billing tier | Environment dependency | The verified suite did not encounter entitlement, quota or billing errors. Sustained throughput and account tier were outside these runs. |
| Developer API receives synthetic demo data | Noncritical limitation | Backend provider opt-in and synthetic record restrictions are in effect. Native browser streaming and enterprise cloud indexing are future scope. |

## Real Gemini and Firebase evidence

The opt-in `test_agent_real_gemini` ran with SDK 2.8.0, real Firebase Auth and a separate Firestore database. The test used the fixture clock for stock freshness. Its log recorded only safe IDs, quantities, workflow states and outcomes. One test passed in 137.71 seconds including setup and all turns. The in-memory variant was skipped by design. This elapsed time is a suite runtime.

| Request or tool | Verified outcome |
| --- | --- |
| `search_knowledge` for C-07 conveyor overheating | Returned `doc-001` and `doc-002`, revision `r1`, using the local scoped knowledge service. Emulator regression opened an authorized citation route and checked scope restrictions. |
| `check_inventory` and `evaluate_stock_options`, C-07 SP-001, two units at `wh-a-01` | Plant A/B/C scenario availability of 0/4/2 was verified in the dispatcher regression. Gemini's connected call returned `stock_transfer` for the eligible remote source. |
| `check_inventory` and `evaluate_stock_options`, C-07 SP-002 | `stock_reservation` for two units at the local warehouse. |
| `check_inventory` and `evaluate_stock_options`, P-02 SP-004 | `procurement` for two units. No eligible source or approved replacement covered the demand. |
| `prepare_work_order` | C-07 routine inspection persisted as a proposal only. No work-order record existed at that point. |
| User correction and Gemini evaluation | Explicit PATCH moved C-07 to C-08. The old confirmation returned `STALE_CONTEXT`. The live tool evaluated SP-005 and returned approved alternate SP-006. A controlled late response was rejected in both local backends. |
| Cancellation and unauthorized approval | The model had no execution tools. Technician review was refused, the draft remained proposed, and the authenticated cancel route changed it to `cancelled` with no work-order record. |
| Explicit confirmation and receipt | The emulator-backed regression confirmed an isolated proposal through the owner route and verified the receipt's record ID and C-08 equipment. Repeating the same tool turn produced one draft ID. |

The automated tool suite also exercised registry schemas, unauthorized context access, unsupported tools, malformed arguments, scoped maintenance, provider failure and mock labeling. The 13 registered tools and existing collection mappings are listed in the [registry](GEMINI_TOOL_REGISTRY.md). [Architecture](AI_AGENT_ARCHITECTURE.md)

## Run locally

Keep the seeded loopback emulators running. To opt in to live text tools, start FastAPI in a fresh PowerShell terminal at the repository root. The saved key stays in the ignored root `.env`.

```powershell
. ./scripts/demo_env.ps1
$env:AGENT_PROVIDER = 'gemini_live'
$env:FRONTEND_ORIGINS = 'http://127.0.0.1:5173,http://localhost:5173'
& ./.venv/Scripts/python.exe -m backend.app
```

Start Vite with `npm --prefix frontend run dev`. In Bhasha Live, select or type an equipment code and enable **Use Gemini for synthetic demo text**. Leave **Allow one proposal** off for read-only use. Enabling it permits a draft for that turn, which appears in the conventional confirmation card. Default local startup uses the labeled mock and keeps direct knowledge search available.

```powershell
. ./scripts/demo_env.ps1
$env:BHASHA_RUN_EMULATOR_TESTS = '1'
$env:BHASHA_RUN_BACKEND_EMULATOR_TESTS = '1'
$env:BHASHA_DEMO_PASSWORD = (Get-Content -Raw -LiteralPath .tools/demo-password.txt).Trim()
& ./.venv/Scripts/python.exe -m pytest -q
$env:BHASHA_RUN_GEMINI_AGENT_TESTS = '1'
& ./.venv/Scripts/python.exe -m pytest -q -s backend/tests/test_backend.py -k test_agent_real_gemini
```

## Acceptance and changes

- [x] Developer API and tool calling verified on the configured model.
- [x] Checked declarations reuse existing identity, knowledge, catalog, inventory and action services.
- [x] Retrieved versioned citations and real synthetic stock. Verified all four deterministic cases.
- [x] Prepared pending actions securely and verified stale, repeat and unauthorized handling.
- [x] Published structured text-turn events and preserved the transaction audit and receipt.
- [x] Backend emulator regression passed with 67 tests, two opt-in Gemini variants skipped, and one existing AnyIO warning.
- [x] Frontend typecheck, lint, production build and four component tests passed.
- [x] Seven local Edge scenarios passed, including the labeled mock agent. The separate opt-in real Gemini Edge scenario also passed, displaying a scoped C-07 citation and opening the authorized source drawer.

Created `backend/app/agents/{enterprise,providers}.py`, `backend/app/models/agent.py`, and the three P008.2 documentation reports. Extended the tool registry, service wiring, API commands, context and inventory services and the existing integration tests. Updated the React Live route, generated API types and client, `.env.example`, API and schema docs, README, progress tracker and prompt archive. No Git commit was created. Runtime-generated files and the private `.env` remain ignored. Read-back confirmed 958 default fixture records, and the key was absent from generated OpenAPI and JavaScript bundles.
