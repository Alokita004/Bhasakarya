# AUDIT-001 — P001 to P007 full workflow verification

Audit date 2026-12-02. All application actions ran against `demo-bhashakarya` and the local emulators. Business writes from the browser suite used a separate `test-p007-…` Firestore database with fresh synthetic observations. The Python backend tests also used isolated fixtures. Default dataset read-back kept the recorded inventory timestamps and checked stored quantities.

## Phase findings

| Phase | Audit finding |
| --- | --- |
| P001 | Workspace, permanent instructions, prompt archive, schema, API, security, UI and migration documents are present. Architecture and roadmap now distinguish the implemented REST/text flow from planned streaming and cloud adapters. |
| P002 | Validator passed 958 records, 20 searchable PDFs and 23 mandatory scenario preconditions. The default emulator contained 18 collections with the same counts, and all 300 inventory rows matched `available_quantity = on_hand - reserved`. C-07 (`a-c-07`) and C-08 (`a-c-08`) are separate records. |
| P003 | Auth and Firestore were listening on loopback, with the `demo-bhashakarya` Hub visible. Technician `demo-a-01`, supervisor `demo-a-04` and administrator `demo-a-05` signed in and matched active employee documents. Restrictive rules and repeat seeding were exercised by the emulator tests. Emulator UI port 4000 was absent in the component fallback. |
| P004 | Normal FastAPI process served health, readiness, Swagger and OpenAPI. Live schema contained 33 paths and 37 component schemas. A profile call without a token returned 401. Approved CORS PATCH preflight returned 200 and an unapproved origin returned 400. Backend tests covered validation, pagination, role and plant scope and readiness failure. |
| P005 | Scoped equipment, inventory and knowledge reads and all six specified inventory decisions passed. Confirm, cancel, expire, replay, context correction and supervisor transitions produced the expected records, state and audit events. |
| P006 | All nine Stitch routes and Settings rendered. Shared shell, typography, theme, voice orb, activity, receipts, WOW empty state and a 390 px Inventory viewport were checked. All 19 extracted files matched the source ZIP byte-for-byte. |
| P007 | The browser exercised real Auth, API reads, isolated Firestore writes, proposal transitions with persisted receipts, missing evidence, failure and retry, and context correction. Text search and local input meter remain the available Bhasha Live modes. |

### Default collection read-back

| Reference or operational collection | Records | Reference or operational collection | Records |
| --- | ---: | --- | ---: |
| `plants` | 3 | `warehouses` | 6 |
| `equipment` | 20 | `parts` | 50 |
| `suppliers` | 10 | `supplier_parts` | 100 |
| `employees` | 15 | `inventory` | 300 |
| `equipment_parts` | 60 | `compatible_parts` | 15 |
| `knowledge_documents` | 120 | `maintenance_tickets` | 100 |
| `pending_actions` | 55 | `work_orders` | 30 |
| `transfer_requests` | 10 | `procurement_requests` | 10 |
| `stock_reservations` | 4 | `audit_logs` | 50 |

## Workflow outcomes

The browser drove user interactions. Emulator-backed API assertions supplied independent checks on server state and records where browser controls cannot perform the operation. The [API matrix](API_INTEGRATION_MATRIX.md) identifies page modules, schemas and collections.

| ID | Outcome | Observed evidence |
| --- | --- | --- |
| E2E-01 Authentication | PASS | Technician browser sign-in, real overview data and supervisor route restriction. Technician, supervisor and administrator matched the live `/auth/me` response. |
| E2E-02 Equipment and knowledge | PASS | C-07 context and maintenance appeared. Overheating SOP opened from a citation. API returned five history records, a valid source locator and denied a restricted revision to the technician. |
| E2E-03 Local reservation | PASS | `test_stock_decisions` recommended reserving SP-002 locally. Browser proposed and confirmed two units at `wh-a-01`, displayed the receipt and read back six available units. API concurrency suite independently checked the stock counters and matched the committed reservation to its execution audit event and receipt. |
| E2E-04 Remote transfer | PASS | Seeded SP-001 availability at A/B/C was 0/4/2. Confirm queued a review. Approval persisted a request from `wh-b-01` to `wh-a-01`; browser showed the receipt. |
| E2E-05 Procurement | PASS | P-02/SP-004 had no eligible availability. Decision recommended procurement. Confirmation queued review. Approval persisted the one-unit shortfall; a second request was rejected. |
| E2E-06 Work order | PASS | Form accepted C-07, confirmed proposal and returned a persisted receipt. Record began `open` and appeared on Overview. |
| E2E-07 Supervisor approval | PASS | Supervisor queue displayed requests. Review committed records and generated one execution audit event per approved action. |
| E2E-08 Unauthorized approval | PASS | Technician saw an access error on the Approvals route. Backend refused technician and administrator approval and concealed cross-plant review. Pending status and absence of an operational record were asserted before valid review. |
| E2E-09 Cancellation | PASS | Browser showed `Cancelled`; API assertion found no matching work order. |
| E2E-10 Duplicate confirmation | PASS | Same-key request replayed its result; a new key on the terminal action returned 409. Only one execution audit event and durable record were observed. |
| E2E-11 Context correction | PASS | Browser changed C-07 to C-08, removed stale confirmation, discarded the previous issue and recalculated SP-005 to approved SP-006. The stale action API rejected confirmation. |
| E2E-12 Concurrent reservations | PASS | Two authorized users raced for the last SP-003 unit. One succeeded and one conflicted; one reservation remained and availability was zero. |
| E2E-13 Missing knowledge | PASS | Unindexed query yielded no citations and the browser explicitly displayed no relevant passages. |
| E2E-14 Backend failure | PASS | Forced dashboard transport failure displayed a service error with neither a replacement metric nor a receipt. After restoring transport, Retry loaded real data. Python separately verified dependency failure returns readiness 503. |
| E2E-15 WOW Moment | INCOMPLETE | Completing a work order left the card in its evidence-unavailable state. There is no verified aggregate duration, documents retrieved, warehouses checked, actions completed or linked workflow record IDs. Existing audit events alone cannot establish a workflow duration or time savings. |

## Security verification

- Actual Auth tokens resolved role and plant on the server. Missing or invalid identity, cross-plant equipment and documents, cross-user action confirmation, and restricted approvals failed with expected protection. Firestore client rules refused access to business data under ordinary user credentials.
- Payload binding, stale revision rejection, replay consistency and concurrent stock checks passed. Confirmed execution reused the stored result and wrote one matching execution event. Browser did not supply roles or write business records directly.
- Source review found a server-side tool boundary limited to reads and proposals. The observed activity DTOs exposed explicit audit data. Private AI reasoning and live model or cloud traffic were outside the running local surface.
- Targeted repository and built-bundle scans checked key shapes, privileged credentials and ignored generated/runtime files. The demo password is stored locally and the production bundle check did not find it. The repository began with no tracked paths, so this result describes current Git-visible material and actual built assets.

## Issue log

| Severity | Finding | Disposition |
| --- | --- | --- |
| P0 | No startup, authentication, authorization bypass, duplication or stock-corruption failure was observed on the audited local runtime. | Local safety checks passed within the exercised cases. |
| P1 | No primary runtime integration issue was observed in the audited paths. | The first expanded run had a test-only dashboard locator issue. The DOM showed the persisted order in a row. Fixed the locator to assert the row and `Open` state. |
| P2 | Architecture, roadmap and REST wording blurred planned voice orchestration and the precise commit timing for restricted requests. | Corrected docs to describe the actual text/REST surface and post-approval writes. Added negative-state and retry coverage. |
| P2 | Local component fallback has no Emulator UI. Original stock observations age; default scope can refuse business actions needing fresh observations. | Use the documented fallback and isolated fresh-stock demo. Default fixtures and safety policy retain their original behavior. |
| P3 | React adapts the Stitch visual content to data-backed states. Workflow highlight, camera, document attachment, cloud SSO, shipment telemetry and unrecorded costs remain unavailable. | Reported in the control inventory and feature matrix. |

Visible differences from Stitch include the simpler login demo shortcuts, consolidated work-order detail drawers, procurement and approval layouts driven by actual queued records, and evidence-backed empty states in place of illustrative maps, charts, costs and productivity figures. The desktop shell, gradients, typography and orb carry over. [Frontend implementation report](FRONTEND_IMPLEMENTATION_REPORT.md)

## Workspace changes

Added the six AUDIT-001 reports. Updated the README, prompt archive, progress tracker, test plan, architecture, roadmap and API contract. Extended `frontend/e2e/workspace.spec.ts` and `backend/tests/test_backend.py`. Application runtime source, approved Stitch references and checked-in fixture files were preserved. The initial working tree contained untracked project files and no staged paths. No Git commit was created by the audit.

See [test commands and service evidence](TEST_EXECUTION_REPORT.md), [frontend controls](FRONTEND_BUTTON_STATUS.md), [requirement counts](FEATURE_COMPLETION_MATRIX.md) and the [readiness verdict](P008_READINESS_REPORT.md).
