# P008.2 Gemini tool registry

The executable registry is in `backend/app/agents/tools.py`. Declared schemas come from Pydantic. Unknown names and extra arguments are rejected. The authenticated context supplies identity, scope and equipment. The transport receives a success `data` object or a typed error and a correlated function response ID.

| Tool | Model arguments | Backend source |
| --- | --- | --- |
| `get_equipment_details` | None | Current scoped, active `equipment` record |
| `get_maintenance_history` | None | Latest five `maintenance_tickets` for the current asset |
| `get_equipment_parts` | None | Shared active catalog, `equipment_parts`, `parts`, and local `warehouses` |
| `search_knowledge` | `query`, optional `kinds` | Local knowledge service, published authorized `knowledge_documents` and versioned passages |
| `check_inventory` | `part_id` | Eligible warehouse observations through `Inventory.rows` |
| `find_approved_alternatives` | `part_id` | Shared catalog, active compatible parts and mappings |
| `evaluate_stock_options` | `part_id`, `warehouse_id`, integer `quantity` | `Inventory.decide` for the current asset |
| `get_request_status` | `action_id` | Scoped `pending_actions` state and persisted receipt where available |
| `get_pending_actions` | None | Active actions owned by the current session and employee |
| `prepare_work_order` | `issue`, `priority`, optional `source_ticket_id` | `Actions.propose` and its work-order DTO |
| `prepare_stock_reservation` | `warehouse_id`, `part_id`, `quantity`, optional `work_order_id`, `primary_part_id` | `Actions.propose` and its reservation DTO |
| `prepare_stock_transfer` | `destination_warehouse_id`, `part_id`, `quantity`, optional `primary_part_id` | `Actions.propose` and its transfer DTO |
| `prepare_procurement_request` | `warehouse_id`, `part_id`, `quantity`, `reason`, optional `supplier_id` | `Actions.propose` and its procurement DTO |

Equipment correction and authorization are explicit authenticated operations. The model-facing registry exposes no confirm, cancel, approve, execute or direct repository operation. Context correction uses `PATCH /contexts/{session_id}`, and cancellation uses `POST /actions/{id}/cancel`. A stale action is invalid against the authoritative revision immediately, and its status is projected as invalidated. [API contract](API_CONTRACT.md#enterprise-text-agent)
