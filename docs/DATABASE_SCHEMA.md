# Firestore schema

Use the default Firestore database. Store UTC server timestamps as Firestore timestamps and serialize them as RFC 3339. Every business document has `data_origin: synthetic | enterprise` and `schema_version: int`. Mutable records also have `created_at`, `updated_at` and a nonnegative `version` incremented on change. Fields below are required except those marked `?`. References store document IDs as strings. Human display codes are separate fields and can be non-unique across plants. Use normalized lowercase URL-safe slugs for reference data, base64url-safe Firebase UIDs for employees, and server-generated opaque IDs for new workflows. Composite IDs use `~`; constituent IDs exclude that delimiter.

The managed synthetic demo reserves the existing fixture IDs for the three provisioned Firebase Auth users. Their employee document IDs and `auth_uid` values match the verified Firebase UID. Other synthetic employee rows stay inactive in managed mode so historical references remain intact without granting sign-in access. Local fixture files are identical across both seed paths.

| Collection | Document key | Fields and validation |
| --- | --- | --- |
| `plants` | `plant_id` | `code, name, active: bool`; unique code. |
| `warehouses` | `warehouse_id` | `plant_id, code, name, active: bool`; unique code within plant. |
| `equipment` | `equipment_id` | `plant_id, asset_code, aliases: string[], type, description, criticality: standard\|critical, status: active\|out_of_service\|retired`; unique normalized asset code per plant. |
| `parts` | `part_id` | `sku, name, unit, active: bool, supplier_ids: string[]`; unique SKU, positive whole units for demand. |
| `inventory` | `warehouse_id~part_id` | `warehouse_id, plant_id, part_id, on_hand: int, reserved: int, observed_at, source`; scope matches warehouse and `0 <= reserved <= on_hand`. |
| `suppliers` | `supplier_id` | `code, name, active: bool, supplied_part_ids: string[], lead_time_days?: int`; unique code, lead time nonnegative. |
| `supplier_parts` | `supplier_id~part_id` | `supplier_id, part_id, active: bool`. Fixture links mirror both catalog arrays. |
| `employees` | Firebase UID | `display_name, role: technician\|supervisor\|administrator, plant_ids: string[], active: bool`; no password material. |
| `equipment_parts` | `equipment_id~part_id` | `equipment_id, part_id, purpose, active: bool`; valid references. |
| `compatible_parts` | `equipment_id~primary_part_id~alternative_part_id` | `equipment_id, primary_part_id, alternative_part_id, status: approved\|withdrawn, approved_by, approved_at, constraints`; distinct active parts and equipment-specific fit. |
| `maintenance_tickets` | `ticket_id` | `plant_id, equipment_id, ticket_code, summary, resolution?, status: open\|resolved\|closed, opened_at, resolved_at?, document_id?`; scope matches equipment. |
| `work_orders` | `record_id` | `action_id, plant_id, equipment_id, issue, priority: routine\|high\|critical, status: open\|in_progress\|completed\|cancelled, requested_by, source_ticket_id?`. |
| `transfer_requests` | `record_id` | `action_id, plant_id, destination_warehouse_id, part_id, quantity, lines: [{source_warehouse_id, quantity}], status: requested\|in_transit\|completed\|cancelled, requested_by`; line sum equals quantity, sources unique and distinct from destination. |
| `procurement_requests` | `record_id` | `action_id, plant_id, warehouse_id, part_id, quantity, reason, supplier_id?, status: requested\|ordered\|received\|cancelled, requested_by`. |
| `stock_reservations` | `record_id` | `action_id, plant_id, warehouse_id, part_id, quantity, status: active\|released\|consumed, requested_by, work_order_id?`. |
| `pending_actions` | `action_id` | `owner_uid, plant_id, kind, payload, payload_hash, context_version, session_id?, approval_required, expires_at, status, confirmed_at?, reviewed_by?, reviewed_at?, review_reason?, record_id?, failure_code?`. When the action moves to awaiting approval, reset expiry to the review deadline. |
| `knowledge_documents` | `document_id~revision` | `document_id, revision, title, kind: manual\|sop\|policy\|ticket, plant_ids, allowed_roles, equipment_ids, storage_key, checksum, status: published\|withdrawn, locator_index`; immutable source bytes for each revision. |
| `audit_logs` | `event_id` | `occurred_at, actor_uid, actor_role, plant_id?, action_id?, record_id?, event_type, outcome, request_id, reason_code?, details`; append-only, sanitized, same origin as the action where applicable. |
| `idempotency_keys` | hash of actor, operation and key | `actor_uid, operation, request_hash, response_status, response_body, expires_at`; store atomically with the transition. Enforce retention beyond the accepted retry window. |
| `voice_sessions` | `session_id` | `owner_uid, plant_id, context_version, equipment_id?, input_pending: bool, status: active\|closed, expires_at`; store authoritative context and revision, without raw audio. |
| `voice_admission` | `gateway` | Bounded maps of ticket hashes and active connection leases. Ticket values bind UID, plant, session, context revision, origin and expiration. Lease values bind UID to the ticket hash and lease expiration. The server updates both maps transactionally. |
| `voice_admission` | `p011-2-2-live-budget` | `attempts`: shared upstream connection-attempt count for the controlled trial. Each successful reservation charges one of five slots before the provider call. |
| `voice_admission` | `p011-2-4-live-budget` | `attempts`, `recording_open`. The release permits two verification attempts. The reserved third is available only when the operator opens recording. The previous trial counter is retained independently. |
| `voice_admission` | `hackathon-judge-live-budget` | `enabled`, `attempts`. Backend-only allowance for the dedicated judge. The transaction validates the shared lease, judge identity, Plant A Technician role and operator reservation before incrementing the judge counter. The maximum is 20 lifetime upstream opens under this allowance. |

```mermaid
erDiagram
  plants ||--o{ warehouses : contains
  plants ||--o{ equipment : hosts
  equipment ||--o{ maintenance_tickets : has
  equipment ||--o{ equipment_parts : uses
  parts ||--o{ equipment_parts : maps
  warehouses ||--o{ inventory : stocks
  parts ||--o{ inventory : counts
  employees ||--o{ pending_actions : owns
  pending_actions ||--o{ audit_logs : produces
```

## Integrity and transactions

P002 adds optional descriptive fixture fields for equipment nameplate, manufacturer, location, maintenance dates, technician, catalog links and source metadata. Employees add `employee_code`, `auth_uid`, `email` and `preferred_language`. The `auth_uid` equals the employee document ID. Inventory adds `minimum_stock`, `reorder_quantity` and a display snapshot `available_quantity`. Business decisions still calculate availability from `on_hand - reserved`. When present, the snapshot is updated with the counters in the same transaction. Historical tickets add fault details, reporter/assignee, priority, parts and versioned document links. Historical display codes are separate from document IDs. [Fixture JSON schemas](../datasets/schemas)

Runtime pending actions include optional `intent` and `receipt` fields. The input in `intent` is retained for transactional revalidation. The receipt is persisted on commit. Idempotency entries store `plant_id` where available so the service can recheck actor scope before replaying an outcome.

`voice_sessions.agent_context` is an optional map maintained by P008.2. It holds `locale`, optional `part_id` and `quantity`, and a bounded list of `evidence` entries containing document ID and revision. The write requires the owner and the current context revision. Equipment correction clears the map. Existing sessions without it load with empty agent context.

P008.3 adds optional `voice_input_id` and `voice_input_expires_at` fields to `voice_sessions`. They bind the input guard to one spoken turn. A compare-and-set release clears that turn's own guard only. P011.2.1 moves ticket claims and connection leases into `voice_admission/gateway`. The document is created on the first live ticket transaction and needs no fixture migration. No raw ticket, Firebase token, audio or voice transcript is written to that document.

P008.4 stores optional server-derived `workflow` on voiced `pending_actions`. It includes `started_at`, `prepared_at`, document IDs, checked warehouse IDs and `completed_at` after a committed record. Approval-wait time can be part of elapsed time. The action transaction writes completion and the actual receipt together. Synthetic seed rows without workflow evidence do not qualify for the highlight.

P008.5 adds optional `voice_sessions.voice_correction`, `pending_actions.invalidation`, and a correction summary and timeline inside `pending_actions.workflow`. The correction transaction persists scoped revision and action updates along with their audit entries. Material business records now keep an equipment ID when supplied. Historic records without these fields remain readable.

## Planned workflow collections

| Collection | Key and purpose |
| --- | --- |
| `workflow_sessions` | Server workflow ID, owner and plant scope, opened/completed timestamps, verified milestone counts, receipt IDs, and observed timing provenance. |
| `agent_events` | Append-only event ID with workflow and actor scope, event kind, timestamp and allowlisted references from the API activity schema. |
| `knowledge_drafts` | Draft ID, reporting employee and plant, structured notes, equipment/part links, source provenance and draft/awaiting-review/approved/rejected status. |
| `approved_knowledge` | Draft ID and approved revision, publishing supervisor, decision time, source and published `knowledge_documents` ID. |

P002 leaves these four collections uninitialized. Historical synthetic audit events cannot supply measured workflow metrics.

Compute availability as `on_hand - reserved`. A missing, stale or inaccessible row is unknown. Scope by authorized source/destination plants and reject retired equipment, inactive warehouses, or mismatched references. Request quantities are positive whole numbers and obey configured limits. A work order may stand alone. Related materials proposals are separate, so each has its own receipt.

Pending kinds are `work_order`, `stock_reservation`, `stock_transfer`, `procurement`. A substitution uses one of these payloads with an explicit substitute and policy evidence. Status starts `proposed`; confirmation moves to `awaiting_approval` or commits to `succeeded`. Supervisor rejection uses `rejected`. Other terminal states are `cancelled`, `expired`, `invalidated`, `failed`. `executing` is reserved for asynchronous connectors. Context change invalidates only unconfirmed conversation proposals. Already-confirmed drafts awaiting approval retain the confirmed payload and are revalidated. A conflicting stock change before execution invalidates the confirmed draft and requires a fresh proposal. Enforce expiry at transition time, independent of cleanup.

A reservation transaction reads the current employee, session when required, pending action, deduplication key, relevant inventory and business references before writing. Verify authorization and stock, then increment `reserved` and persist the reservation, action outcome, audit entry and idempotency result together. Release decrements reserved. Consumption decrements both reserved and on-hand in a guarded transaction. Transfer/procurement request creation revalidates decision inputs and records a request only. Terminal retries with the same key return the saved outcome. Different keys cannot repeat a committed action. Transient failure leaves retryable state. Keep error details out of durable records except sanitized reason codes.

## Query design

Plan composite indexes for equipment by plant and asset code, inventory by part and plant, ticket history by plant/equipment/date, resource lists by plant/status/date, approval queue by plant/status/creation date, and audit by plant or action and time. Use deterministic document-ID tie-breakers for paging. Firestore has no foreign-key constraints. Validate seed data before import and enforce cross-record invariants in services. Exact indexes and Firestore rules are Phase 3 artifacts.
