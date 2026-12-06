# Architecture decisions

P010.2 keeps the same business services and contracts behind separate Firebase providers. Local uses loopback Auth and Firestore emulators. The managed demo accepts only the approved project, uses ADC and bundled synthetic knowledge, and keeps AI in mock mode until credentials and deployment are approved separately.

Accepted design decisions for Phase 1. Revisit an entry with a recorded decision when assumptions materially change.

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| ADR-001 | One FastAPI modular monolith with React/TypeScript client | Share models, security and transaction boundaries. Scale together until there is evidence that separate services are needed. |
| ADR-002 | Select local or cloud ports at startup | Work offline using emulators, local knowledge and mock AI. Reject mixed settings and keep production dependencies behind explicit adapters. |
| ADR-003 | Model emits typed read/proposal intents | The deck lists a commit tool. Implement that responsibility behind an authenticated user API action so the model cannot execute. |
| ADR-004 | Firestore transactions and durable idempotency | Prevent oversubscription, make audit/receipt atomic locally, and design future external side effects around reconciliation. |
| ADR-005 | Versioned knowledge citations with scope checks | Preserve evidence lineage across retrieval providers and prevent stale or unauthorized documents from backing answers. |
| ADR-006 | Voice gateway with shared Firestore admission and server-side context revisions | Atomically consumes single-use tickets across gateway instances, bounds active sockets, and prevents stale drafts from surviving asset changes. The browser can recover persisted application context after disconnect. |
| ADR-007 | Explicit MVP approval policy | Supervisor is independent from the requester. Use approvals for all transfers, procurement, substitutions and critical work orders. Record restrictions and status visibly. |
| ADR-008 | Separate demo evidence from operational baselines | Measure the mock flow, then native voice and pilot performance in their actual environments. Keep reference economics illustrative. |
| ADR-009 | Partial stock can inform procurement | Consolidate eligible source coverage to determine shortfall. Requests do not reserve or move stock. Manual inventory fulfillment remains a separate lifecycle. |
| ADR-010 | Deliberate confirmation control for the MVP | Read back the exact draft in voice and text. Use an authenticated button or keyboard activation for commitment while spoken confirmation is evaluated separately. |
| ADR-011 | Insert-only local fixture seeding | Atomic create preconditions preserve existing IDs, changed stock and runtime additions. Separate export, restore and fresh-session commands make replacement deliberate. |
| ADR-012 | Canonical local fixture time and storage | Shipment and approval scenarios use the fixed fixture clock. Markdown is the canonical knowledge object, and searchable PDFs have separate integrity metadata. |
| ADR-013 | Explicit synthetic text-agent provider | Keep local mock as default. An opt-in Gemini Developer API session dispatches scoped tools, while the browser renders server-verified facts and uses authenticated REST transitions for operational actions. |
| ADR-014 | Revision-bound push-to-talk gateway | Use short-lived, single-use capabilities in the local process. Give each spoken turn a bounded upstream Gemini session and an authoritative input guard. Keep streamed audio and transcripts ephemeral. Expand process-local tickets and transport only when cloud hosting is authorized. |

See [architecture](ARCHITECTURE.md), [schema](DATABASE_SCHEMA.md), [API](API_CONTRACT.md) and [security model](SECURITY_MODEL.md).
