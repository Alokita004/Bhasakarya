# API contract

Managed mode verifies Firebase ID tokens against the approved project via Firebase Admin SDK, checks revocation and disabled account state, then loads the active Firestore employee by verified UID. An authenticated identity without a matching active employee receives HTTP 403 for protected routes. Protected resource and plant scopes use the same contracts as the emulator.

The REST reads and action workflow below are implemented through P007. The real-time voice section is planned. JSON properties use snake_case. IDs follow the [Firestore schema](DATABASE_SCHEMA.md). Types in brackets are arrays, `?` denotes an optional property, and `id` denotes a string identifier. Use UTC RFC 3339 timestamps, positive integer quantities and strict payload validation. Cursors are opaque, scope-bound and filter-bound. Local cursors expire when the process restarts. Lists accept `limit` (default 20, maximum 100) and `cursor?`, and return `{items, next_cursor?}`.

Authenticate with a Firebase ID token in `Authorization: Bearer <token>`. Sign in, refresh tokens and sign out through the Firebase client SDK connected to the configured Auth instance. The API verifies the token, employee status, role and applicable plant scope per request. Public health checks return only service state. Clients generate a fresh `Idempotency-Key` for each distinct POST mutation and reuse it on retries. A key is an opaque UUID scoped to user and operation/target. Backend binds it to a canonical body hash. Voice tickets are the exception and always mint a fresh credential. Retain mutation replay records for at least 24 hours and retain the durable action status beyond that window.

## Reads

Paths are relative to `/api/v1` except health checks. Resource lists are filtered by `plant_id` and, where applicable, `status?`.

| Method and path | Request | Success response and access |
| --- | --- | --- |
| GET `/health/live` | None | 200 `{status:"ok"}`, public. |
| GET `/health/ready` | None | 200 `{status:"ready"}` or 503 with standard error, public. Validate configured core dependencies. Voice provider failures are feature-level. |
| GET `/auth/me` | None | 200 `{uid, display_name, role, plant_ids:[id], mode:"local"\|"cloud"}`, active employee. |
| GET `/dashboard` | `plant_id` | 200 `{plant_id, work_order_counts:{status:int}, pending_approval_count:int?, recent_actions:[Action]}`, plant-scoped employees with role-specific summaries. |
| GET `/catalog` | `plant_id` | 200 `{parts,warehouses}` with active part metadata, published suppliers, compatible in-plant equipment and approved alternatives. Local destination warehouses are scoped to the plant. |
| GET `/equipment` | `plant_id, asset_code?, q?` | 200 page of `Equipment`, plant-scoped employees. |
| GET `/equipment/{id}` | Path ID | 200 `Equipment`. |
| GET `/equipment/{id}/history` | Path ID and pagination | 200 page of `{ticket_id,ticket_code,summary,resolution?,status,opened_at,resolved_at?,document_id?}`, plant-scoped. |
| GET `/inventory` | `part_id, plant_id, warehouse_id?` | 200 page of `StockRow`, plant is the request origin. A technician can read authorized remote availability for this origin through the business policy, with route scope enforced upon execution. |
| POST `/inventory/decisions` | `{plant_id,warehouse_id,part_id,quantity,equipment_id?}` | 200 scoped read-only recommendation with coverage, transfer lines, shortfall or substitute where applicable. The selected warehouse supplies local stock for the decision. |
| POST `/knowledge/search` | `{query,plant_id,equipment_id?,kinds?:[kind],limit?}` | 200 `{citations:[Citation]}`, authorized equipment and documents only. Read-only POST. |
| GET `/knowledge/documents` | `plant_id` plus pagination | 200 page of published revisions with title, type, origin and authorized source URL. Uses the same ACL as search. |
| GET `/knowledge/documents/{id}/revisions/{revision}` | Path IDs | 200 approved content bytes with verified content type or an authorized download. |
| GET `/work-orders`, `/reservations`, `/transfers`, `/procurement-requests` | Filters and pagination | 200 page of `Record`, actor ownership or explicit supervisory/admin read scope within plant. |
| GET `/work-orders/{id}`, `/reservations/{id}`, `/transfers/{id}`, `/procurement-requests/{id}` | Path ID | 200 `Record`, same scope as lists. |
| GET `/actions/{id}` | Path ID | 200 `Action`, owner or scoped supervisor/admin. |
| GET `/approvals` | `plant_id` and pagination | 200 page of awaiting-approval `Action`, supervisor in plant scope. |
| GET `/audit` | `plant_id, action_id?, event_type?, from?, to?` and pagination | 200 page of `{event_id,occurred_at,actor_uid,actor_role,plant_id,action_id?,record_id?,event_type,outcome,request_id,reason_code?}`, scoped supervisor/admin. |
| GET `/activity` | `plant_id, action_id?` and pagination | 200 page of persisted action audit events. Technician access is scoped to their events or actions. |

`Equipment = {id, plant_id, asset_code, type, description, criticality, status, data_origin}`.

`StockRow = {plant_id, warehouse_id, part_id, availability:known|unknown, available_qty?, as_of?, source?, data_origin?}`. Omit quantity when unknown. Include eligible warehouses with unknown rows, rather than silently excluding them. List pagination does not determine server-side aggregate stock.

`Citation = {document_id, revision, title, kind, locator:{page?,section?}, snippet, url, data_origin}`. At least one locator is required. Use an API-relative authorized URL and a validated document passage.

`Record = {id, action_id, kind, plant_id, status, requested_by, created_at, updated_at, payload, data_origin}`. The payload and status are projected from the matching persisted schema. Its persisted resource status is independent of the proposal status.

## Confirmed action workflow

| Method and path | Request | Success response and access |
| --- | --- | --- |
| POST `/actions` | `{kind,plant_id,payload,session_id?,context_version?}` | 201 `Action`; scoped actor, normalized and derived server-side. The voice gateway invokes the same proposal service for typed intents. |
| POST `/actions/{id}/confirm` | `{decision:"confirm",payload_hash,context_version}` | 200 `Action` with receipt when committed, or 202 `Action` awaiting approval. Restricted transfer and procurement records and receipts are created on approval. Owner only. |
| POST `/actions/{id}/cancel` | `{reason?}` | 200 `Action`; owner may cancel proposed/awaiting approval. A committed resource requires its own future lifecycle command. |
| POST `/actions/{id}/approval` | `{decision:"approve"\|"reject",payload_hash,reason}` | 200 `Action`, with receipt on successful synchronous commit, or 202 if asynchronous. Scoped supervisor, distinct from owner. |

`Action = {id, owner_uid, kind, plant_id, payload, payload_hash, status, context_version, session_id?, approval_required, expires_at, receipt?, failure_code?, data_origin}`. A standalone draft has context version 0. An attached draft uses the current authoritative session revision, with ownership and plant checked. The payload hash covers canonical normalized intent including scope and context. A `Receipt = {action_id, record_id, kind, record_status, committed_at, record_url, data_origin}` exists after a confirmed, successful write.

| Kind | Proposal input payload | Normalized proposal |
| --- | --- | --- |
| `work_order` | `{equipment_id,issue,priority,source_ticket_id?}` | Validate equipment, priority and references. |
| `stock_reservation` | `{warehouse_id,part_id,quantity,equipment_id?,work_order_id?,primary_part_id?}` | Verify local warehouse and authorized links. If substituting, resolve approved compatibility for `equipment_id`, with `part_id` the alternative. |
| `stock_transfer` | `{destination_warehouse_id,part_id,quantity,equipment_id?,primary_part_id?}` | Server derives `lines:[{source_warehouse_id,quantity}]` and `demand_quantity`. The input quantity is total demand. Normalized quantity is the remote transfer amount. |
| `procurement` | `{warehouse_id,part_id,quantity,reason,supplier_id?,equipment_id?}` | Server resolves `demand_quantity`, coverage and shortfall. The normalized quantity is the shortfall and requires approval. |

Transfer and procurement normalization snapshot eligible inventory scope and decision inputs in the proposed payload. Show the snapshot in the read-back where relevant. A stale route or changed stock affecting the agreed action returns a conflict and fresh proposal is required. Set expiry server-side under policy, with MVP defaults of 10 minutes to confirm and 24 hours from confirmation to review. Audit success and rejected transitions with request correlation. Same-key replay returns the stored result. Use GET for current status.

Conversation drafts require an equipment ID and the authoritative session revision. An input in progress temporarily returns `409 CONTEXT_PENDING`. A corrected context invalidates the old proposal.

P007 adds `POST /contexts` with `{plant_id,equipment_id}` and `PATCH /contexts/{session_id}` with `{equipment_id,context_version}`. Both return `{session_id,context_version,equipment_id}`. Contexts belong to the authenticated requester and plant. PATCH checks the current revision in Firestore and reuses the existing stale-proposal guard. These are temporary context operations. The action lifecycle remains the only path to business writes.

Dashboard responses also include `equipment_count`, `active_fault_count` and `inventory_counts`. The fault count represents open maintenance tickets. Inventory counts are per local warehouse observation and distinguish available, out-of-stock and unknown rows.

## Enterprise text agent

| Method and path | Request | Result |
| --- | --- | --- |
| GET `/agent/config` | Firebase bearer token | `{provider:"mock"\|"gemini_live"}` for the current server. |
| POST `/contexts/{session_id}/agent-turns` | `{context_version,turn_id,text,locale?,allow_proposal?}`. `turn_id` is a UUID, `text` has 1–500 characters, and `locale` is `en-IN`, `hi-IN` or `hinglish`. An explicit proposal opt-in defaults to false. | `{provider,context_version,message,events,citations,inventory,observations,decision?,proposal?,error_code?}`. Scope and revision are server-verified. A provider failure may return `error_code` alongside already-verified tool results and a persisted draft. |

Agent events include `kind`, `occurred_at`, `context_version`, and optional `tool`, `action_id` and `code`. They contain application milestones and safe errors. Equipment correction PATCH responses also include `events` for the committed context change and superseded proposals. Stale turns return 409, including late results that arrive after correction. Use the existing authenticated confirm, cancel and supervisor review routes for operational transitions. A draft returned by an agent turn has no execution authority. [Tool registry](GEMINI_TOOL_REGISTRY.md)

## Errors

`{error:{code,message,request_id,retryable,details?}}` is returned for failures. Field validation details name the field and issue without echoing secrets.

| HTTP | Representative codes |
| --- | --- |
| 400 | `INVALID_REQUEST`, `IDEMPOTENCY_KEY_REQUIRED` |
| 401 | `AUTH_REQUIRED`, `TOKEN_EXPIRED` |
| 403 | `FORBIDDEN`, `PLANT_SCOPE_REQUIRED` |
| 404 | `NOT_FOUND` including concealed protected records |
| 408 | `BODY_TIMEOUT` on a public cloud mock mutation with an incomplete body after five seconds |
| 409 | `STALE_CONTEXT`, `STOCK_CHANGED`, `STATE_CONFLICT`, `IDEMPOTENCY_MISMATCH` |
| 410 | `ACTION_EXPIRED` |
| 413 | `BODY_TOO_LARGE` on a public cloud mock mutation body over 64 KiB |
| 422 | `VALIDATION_FAILED`, `INSUFFICIENT_EVIDENCE` |
| 429 | `RATE_LIMITED`, include `Retry-After` |
| 503 | `DEPENDENCY_UNAVAILABLE`, `VOICE_UNAVAILABLE` |

The public cloud mock configuration requires an active employee to call `/ready` or `/health/ready`. The public `/health` and `/health/live` return only `{"status":"ok"}`. Documentation endpoints are disabled. Authenticated mock operations remain subject to the ordinary role and plant rules.

## Real-time voice

Voice tickets keep the existing wire format. A claim consumes the ticket atomically across gateway instances and binds a lease to the current employee and origin. A new connection requires a fresh ticket. Live cloud mode admits one active socket for the demo, with `VOICE_RATE_LIMIT` on excess admission. A connection stops by the earlier of 180 seconds and Firebase-token expiry. Mock mode keeps native voice unavailable.

Cloud `session.start` includes `id_token` in the first encrypted WebSocket message. The verified Firebase UID must match the ticket owner. The cloud trial renews a short Firestore lease within the connection's hard deadline. `VOICE_TRIAL_LIMIT` indicates that the current upstream allowance has been spent or that the recording slot is still locked. An automated protocol client may omit `playback_stop_ms` when it cannot measure browser playback.

The dedicated Plant A Technician judge has a separate, persistent allowance of 20 Gemini Live connection attempts. Each upstream open counts before the provider call, including a replacement generation. Ticket issuance and connection admission share the same Firestore limits across instances. While the operator recording window is open and its slot remains unused, judge ticket issuance, new claims, and new upstream opens return `VOICE_TRIAL_LIMIT`. An already admitted judge socket can finish within its current lease. It cannot start another upstream turn during the recording window.

P008.4 adds authenticated POST `/api/v1/actions/{action_id}/voice-ack?locale=en-IN` which returns a no-store PCM WAV for a persisted voice action's status. It rereads action scope and verifies the receipt's record before describing a commit. GET `/api/v1/contexts/{session_id}/voice-actions?context_version=…` returns the owner's recent voice actions for recovery. PATCH context accepts optional `quantity` and advances the revision when equipment or quantity changes. `requests.status` carries structured tool-observed action/record state. Dashboard `wow` is present when the latest eligible measured workflow committed today UTC. It contains the actual receipt, elapsed milliseconds and verified document and warehouse references.

P008.3 implements push-to-talk for the explicit local Gemini provider. GET `/agent/config` also returns `voice_enabled`. Mint a ticket at POST `/api/v1/voice/tickets` with `{plant_id,session_id,context_version}`, a verified Firebase bearer token and the permitted browser Origin. The session must already be bound to synthetic demo equipment. The 201 response is `{ticket,expires_at}` with `Cache-Control: no-store`. Tickets are single-use, valid for at most 30 seconds and bounded by the verified ID token expiry. They reside in the local worker as hashes. The browser never receives the Gemini API key.

Connect to `/api/v1/ws/voice` on the configured loopback API. The gateway checks the exact Origin before acceptance and gives the client five seconds to send `session.start`. Credentials stay in the first frame body. Client frames use `{v:1,type,id,payload}`. Server frames use `{v:1,type,seq,payload}` with increasing `seq`. Each turn event includes `turn_id`, `generation` and `context_version`.

| Direction | Event | Payload or behavior |
| --- | --- | --- |
| Client ? server | `session.start` | `{ticket,locale,mode:"push_to_talk"}` |
| Server ? client | `session.ready` | Verified session, plant, equipment, revision and provider |
| Client ? server | `input.start` | `{allow_proposal?:boolean}`. The server starts an upstream turn and locks confirmation for that context. |
| Server ? client | `input.ready` | Capture may begin for this generation. |
| Client ? server | `audio.in` | `{pcm_b64,chunk_seq}`. Exactly 640 decoded bytes of 16 kHz mono PCM16 LE per 20 ms frame. Sequence begins at zero. |
| Client ? server | `input.end`, `input.interrupt` | Empty payload. Finish the spoken request or explicitly stop the current turn. |
| Server ? client | `transcript.partial`, `transcript.final` | `{speaker,text}` plus turn metadata. The client assembles incremental fragments. |
| Server ? client | `audio.out` | `{pcm_b64,chunk_seq}` plus turn metadata. Decoded audio is mono PCM16 LE at 24 kHz. |
| Server ? client | `agent.activity`, `knowledge.citations`, `inventory.snapshot`, `action.updated` | Verified tool events, citations, rows/decision, and persisted proposal state. |
| Server ? client | `playback.stop`, `turn.completed` | Termination reason or turn status with turn metadata. A completed turn releases its own input guard before publishing the final event. |
| Server ? client | `error` | Sanitized `{code,message}` followed by a WebSocket close for failed connections. |

The local launcher bounds incoming WebSocket frames at 32 KiB. The gateway checks sequence, sample format, duration, connection count and session lifetime. Playback discards other revisions, other generations and explicitly interrupted packets. A fresh connection receives a fresh ticket. Pending writes are never replayed from audio. Device I/O, PCM buffers and transcripts remain ephemeral. Native speech does not authorize an action. Confirmation, cancellation, equipment correction and supervisor review use the existing authenticated REST controls.

P008.5 adds `barge_in` mode, `input.barge`, `provider.interrupted` and `context.updated`. An owner-scoped `GET /api/v1/contexts/{session_id}` recovers the current revision. The new follow-up correction tool can update authorized contextual details or cancel an unconfirmed draft under the spoken evidence guard. Confirmation and review continue through authenticated REST controls. [Voice streaming protocol](VOICE_STREAMING_PROTOCOL.md)
