# P008.4 implementation report

2026-12-03 · Local demo project and Gemini Developer API

## Prior milestones

- P008.1 established live access to the configured model, native PCM output and blocking function calling. Account-wide quota, sustained load, interruption and comparative Hindi/Hinglish speech quality remain unverified. [Connectivity report](GEMINI_CONNECTIVITY_REPORT.md)
- P008.2 verified scoped enterprise function calling, versioned knowledge, inventory, alternatives and context correction using actual Gemini and Firebase Emulator data. [Agent report](P008_2_IMPLEMENTATION_REPORT.md)
- P008.3 verified browser microphone capture with a synthetic fixture, authenticated WebSocket audio, real tool invocation and native playback. Physical audio devices and acoustic interruption remain open. [Native audio report](P008_3_VOICE_REPORT.md)

## Implementation

Browser PCM capture reaches the authenticated FastAPI voice gateway. The gateway binds the Gemini session to the server-verified employee, plant, equipment context and revision. The existing dispatcher retrieves equipment, maintenance history, authorized documents, compatible parts and eligible suppliers. The existing inventory service calculates local availability, authorized transfer paths, approved substitutes and unmet procurement quantity. Status reads resolve scoped action IDs, business record IDs and the employee’s recent requests.

Gemini can use the existing four preparation tools after the employee enables a proposal for that turn. Confirmation uses the displayed authenticated control. Reservation checks current inventory in the transaction. Transfer and procurement confirmation joins the approval queue, and the existing supervisor endpoint executes only after a permitted approval. Cancel and quantity or equipment correction retire obsolete proposals. Successful transactions persist the business record, receipt, audit history and completion timestamp together.

Bhasha Live shows observed activity, the proposal, verified status, the receipt and a link to its persisted business record. If a network error interrupts the voice connection, the same authenticated owner can recover the latest draft. The Actions and Approvals pages can replay spoken status. The acknowledgement endpoint reads the current action and its committed record when applicable, requests a short Gemini Live WAV in a tool-free session and checks its transcript before returning it. Overview shows the latest accessible voiced workflow committed that UTC day with elapsed time and actual document and warehouse counts. Approval wait is included in the elapsed time.

## Registered tools used

The read path uses `get_equipment_details`, `get_maintenance_history`, `get_equipment_parts`, `search_knowledge`, `check_inventory`, `find_approved_alternatives`, `evaluate_stock_options` and `get_request_status`. The write-intent path uses `prepare_work_order`, `prepare_stock_reservation`, `prepare_stock_transfer` and `prepare_procurement_request`. The existing cancellation tool directs the user to authenticated controls.

## Acceptance and readiness

**READY FOR P008.5**

Real Gemini prepared the four primary requests. Edge verified work-order confirmation, the real spoken acknowledgement, receipt rendering and Overview refresh. Isolated API runs verified the reservation, transfer and procurement commits, including queued and committed transfer speech. Authenticated supervisor approval created the transfer and procurement records, while technician review was denied.

The controlled and emulator suites verified alternative selection, stock revalidation, database and provider failures, stale and cancelled draft rejection, duplicate confirmation, scoped status, audit milestones and measured dashboard data. The final Python run passed 71 tests with eight explicit real-provider skips. Frontend lint, build and four component tests passed. The default Edge run passed six cases, and its one failing outage case passed after the duplicate-alert fix.

Pending manual coverage includes physical microphone and speaker use, comparative Hindi/Hinglish speech, and the finer-grained spoken status and alternative scenarios. The three material cases used the native backend gateway with synthetic input. Their page and queue behavior was covered by the regular browser tests. No automatic acoustic interruption work was scheduled for this phase.

## Files and startup

Backend changes are in `agents/{acknowledgement,providers,tools}.py`, `api/{commands,reads}.py`, `models/contracts.py`, `services/{actions,context}.py` and `ws/voice.py`. Frontend changes are in `ActionAcknowledgement.tsx`, `useLiveVoice.ts`, `Live.tsx`, `Actions.tsx`, `Approvals.tsx`, `Overview.tsx`, `services/api.ts` and the generated OpenAPI types. The targeted tests are in `backend/tests/test_backend.py` and `frontend/e2e/workspace.spec.ts`.

The [workflow guide](VOICE_TO_ACTION_WORKFLOWS.md) contains the exact Windows commands, seeded employee roles, and walkthrough. The [test report](VOICE_TO_ACTION_TEST_REPORT.md) records test results and the [feature matrix](FEATURE_COMPLETION_MATRIX.md#p0084-verification) records acceptance by workflow.

The workspace is on an unborn `main` branch. Phase work resides in the existing untracked workspace tree with no staged files or commits. The complete supplied brief appears in the [prompt archive](../Prompt.md#p0084--complete-voice-to-action-enterprise-workflow-integration).
