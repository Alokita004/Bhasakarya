# Architecture

FastAPI hosts one modular monolith. The implemented REST API uses Pydantic models, identity checks and business services. The planned WebSocket gateway will reuse the same policy and service boundaries. The React/TypeScript client uses Vite, Tailwind, custom shared components with Radix Dialog, Lucide, Framer Motion and Web Audio for local input levels. The FastAPI process owns persistence credentials and will own provider credentials when live AI is enabled.

```mermaid
flowchart LR
  UI[React voice and operations workspace] -->|REST and WebSocket| API[FastAPI gateway and policy checks]
  UI --> Auth[Firebase Auth]
  API --> Auth
  API --> Agent[Voice session and orchestration]
  Agent --> Voice[Mock AI or Gemini Live]
  Agent --> Search[Authorized retrieval]
  Search --> Knowledge[Local files or Discovery Engine and Cloud Storage]
  Agent --> Reads[Equipment and inventory reads]
  Agent --> Proposal[Proposal service]
  API --> Exec[Confirmation and approval service]
  Proposal --> Store[(Firestore)]
  Reads --> Store
  Exec -->|Transactions and audit| Store
  Exec -.->|Future connector| Ext[Authorized CMMS and inventory services]
```

## Responsibilities and ports

Routes in `app/api` parse requests and call services. `app/agents` exposes scoped reads and proposal intents. `app/services` owns session revisions, policy-aware workflows and inventory decisions. `app/db` supplies repositories and transaction boundaries. `app/security` resolves actors and scope. `app/models` defines Pydantic DTOs and enums. Streaming under `app/ws` and cloud provider adapters are planned.

| Port | Required interface and guarantees | Local / cloud implementation |
| --- | --- | --- |
| Identity | `verify(id_token) -> Identity(uid, expires_at)`. Resolve an active employee and authorized plant scope separately for business operations. | Firebase Admin against Auth Emulator / Firebase Auth |
| Business store | `repositories` for scoped lookup, `transaction(callback) -> result` for conditional reads and writes. Callback may repeat and cannot perform external side effects. | Firestore Emulator / Cloud Firestore |
| Knowledge | `search(actor, filters, query, limit) -> citations`, `open(actor, document_id, revision) -> document`. Return only authorized, versioned evidence with resolvable locators. | Manifest-backed local retrieval / Discovery Engine search plus approved Cloud Storage objects |
| Voice | `open(config) -> session`; session accepts audio, text, typed tool results and interruption, emits typed transcript, audio, turn, proposal-intent and error events. Credentials and vendor payloads stay server-side. | Deterministic mock events / Gemini Live via Google Gen AI SDK |
| CMMS | `find_history(scope, equipment_id)`, `create_order(validated_command, idempotency_key) -> receipt`, `get_status(reference)`. Unknown outcomes are reconcilable. | Firestore service in shared transaction / Firestore baseline, then approved CMMS connector |
| Inventory | `get_stock(scope, part_id)`, `reserve(validated_command, idempotency_key)`, `request_transfer(...)`, `request_procurement(...)`, `get_status(reference)`. Expose freshness, atomic reservation semantics and authoritative references. | Firestore service in shared transaction / Firestore baseline, then approved inventory connector |

Business services derive a normalized proposal using actor, equipment, current session revision, and policy. A model never receives an execution tool. The gateway may persist a proposal as control state through the proposal service. An authenticated user explicitly confirms the exact draft. Confirmation and final approval use backend authorization and fresh data. Local business writes, idempotency, outcome and audit event share a transaction. External connectors would require a transactional outbox, durable dispatch key, and reconciliation before cloud connector enablement. Surface unknown outcomes as pending and reconcile before attempting another external side effect.

## Inventory routing

```mermaid
flowchart TD
  A[Resolve asset, part and quantity] --> B{Critical issue?}
  B -->|Yes| E[Escalate per authorized procedure]
  B -->|No| C{Stock data complete and fresh?}
  C -->|No| U[Show unknown and clarify or retry]
  C -->|Yes| D{Local stock covers quantity?}
  D -->|Yes| R[Propose local reservation]
  D -->|No| F{Authorized remote stock covers remainder?}
  F -->|Yes| T[Propose transfer for remainder]
  F -->|No| S{Approved substitute covers full demand?}
  S -->|Yes| P[Propose substitute with approval]
  S -->|No| N[Propose procurement for shortfall]
```

Prefer the selected warehouse, then sort eligible remote warehouses by available quantity descending and ID ascending. Aggregate across eligible warehouses for availability, and disclose partial local and remote coverage. One transfer request can include multiple source warehouses. Transfer and procurement requests record demand and do not hold or move stock. Preserve the detected shortfall and the amount covered by measurable stock. For a substitution, require one active compatible spare that fits the equipment and covers demand through the same reservation or transfer rules. Rank multiple eligible substitutes by part ID after applying compatibility constraints and prefer local fulfillment. A supervisor must approve substitutions. Critical cases follow policy escalation, with no inferred repair or autonomous action.

## Enterprise text agent

P008.2 adds authenticated REST turns, an allowlisted dispatcher and an explicit Developer API or mock provider. Both providers use the same scoped business services. The browser renders verified results and retains separate confirmation and review controls. [Agent architecture](AI_AGENT_ARCHITECTURE.md)

## Voice and observability

P008.3 connects the browser AudioWorklet, authenticated local WebSocket, Gemini Live, and browser playback. Push-to-talk sends explicit audio boundaries and streams PCM. Server-side tool dispatch and version checks apply to voice, with the same proposal and confirmation policy. See the [voice report](P008_3_VOICE_REPORT.md) for current behavior and the remaining audio milestones.

P008.5 adds optional speech-triggered interruption, generation-scoped playback cancellation and auditable context correction to the same gateway. [Intelligent barge-in architecture](INTELLIGENT_BARGE_IN_ARCHITECTURE.md)

The hosted judge and recording operator share one Firestore-backed connection lease. Each has a separate upstream attempt counter. Opening the recording window blocks new judge claims and judge upstream turns while existing judge connections drain. The judge counter requires explicit enablement and persists across Cloud Run revisions.

Capture and resample audio in an AudioWorklet with bounded queues and optional browser noise suppression. Start in push-to-talk for noisy settings, with hands-free mode where supported. On interruption, stop playback immediately and invalidate older audio generations. The browser disables confirmation during new input and the gateway sets `input_pending` on the session when it accepts that input. Confirmation of a proposed voice action reads this guard and the context revision in the transaction. On correction, atomically advance the revision and clear the guard after the new context is resolved. Older proposals are invalid immediately through revision mismatch, even if their stored status is updated later. Refresh relevant sources and stock. Reconnect using a short-lived ticket and reload persisted status. Use the [event contract](API_CONTRACT.md), [security model](SECURITY_MODEL.md), and [test plan](TEST_PLAN.md) for boundaries and timing.

## Planned capability boundaries

Bhasha Live owns input and conversation state. Bhasha Action owns grounded reads, proposals, authorization and commits. Live Agent Activity projects explicit typed events from those boundaries. The action-executed and receipt events require a persisted outcome. Exclude prompts, hidden reasoning and raw evidence from activity payloads.

Bhasha Vision can produce an unverified nameplate candidate. Resolve it through scoped equipment lookup and accept a user-confirmed asset only through the normal revision transition. Bhasha Memory drafts remain outside published retrieval until a separate supervisor decision publishes an immutable version with author, reviewer and source provenance. The optional daily highlight selects a completed workflow session backed by telemetry and receipts, then uses the measurement protocol to determine which metrics can be shown.
