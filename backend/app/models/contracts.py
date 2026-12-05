"""HTTP contract models. Each business command has a distinct validated payload."""
from datetime import datetime
from typing import Annotated, Any, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Id = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9_~-]{0,199}$")]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
Quantity = Annotated[int, Field(strict=True, ge=1, le=10000)]
Version = Annotated[int, Field(strict=True, ge=0)]
Kind = Literal["work_order", "stock_reservation", "stock_transfer", "procurement"]
DocumentKind = Literal["manual", "sop", "policy", "ticket"]
Role = Literal["technician", "supervisor", "administrator"]
Priority = Literal["routine", "high", "critical"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class WorkOrderInput(StrictModel):
    equipment_id: Id
    issue: ShortText
    priority: Priority
    source_ticket_id: Id | None = None


class ReservationInput(StrictModel):
    warehouse_id: Id
    part_id: Id
    quantity: Quantity
    equipment_id: Id | None = None
    work_order_id: Id | None = None
    primary_part_id: Id | None = None


class TransferInput(StrictModel):
    destination_warehouse_id: Id
    part_id: Id
    quantity: Quantity
    equipment_id: Id | None = None
    primary_part_id: Id | None = None


class ProcurementInput(StrictModel):
    warehouse_id: Id
    part_id: Id
    quantity: Quantity
    reason: ShortText
    supplier_id: Id | None = None
    equipment_id: Id | None = None


INPUTS = {"work_order":WorkOrderInput, "stock_reservation":ReservationInput,
          "stock_transfer":TransferInput, "procurement":ProcurementInput}


class Proposal(StrictModel):
    kind: Kind
    plant_id: Id
    payload: dict[str, Any]
    session_id: Id | None = None
    context_version: Version | None = None


class Confirm(StrictModel):
    decision: Literal["confirm"]
    payload_hash: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
    context_version: Version


class Cancel(StrictModel):
    reason: ShortText | None = None


class Review(StrictModel):
    decision: Literal["approve", "reject"]
    payload_hash: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
    reason: ShortText


class Profile(BaseModel):
    uid: Id
    display_name: str
    role: Role
    plant_ids: list[Id]
    mode: Literal["local", "cloud"]


class Health(BaseModel):
    status: Literal["ok", "ready"]


class Equipment(BaseModel):
    id: Id
    plant_id: Id
    asset_code: str
    type: str
    description: str
    criticality: Literal["standard", "critical"]
    status: Literal["active", "out_of_service", "retired"]
    data_origin: str


class Ticket(BaseModel):
    ticket_id: Id
    ticket_code: str
    summary: str
    resolution: str | None = None
    status: str
    opened_at: datetime
    resolved_at: datetime | None = None
    document_id: Id | None = None


class StockRow(BaseModel):
    plant_id: Id
    warehouse_id: Id
    part_id: Id
    availability: Literal["known", "unknown"]
    available_qty: int | None = None
    as_of: datetime | None = None
    source: str | None = None
    data_origin: str | None = None


class StockInput(StrictModel):
    plant_id: Id
    warehouse_id: Id
    part_id: Id
    quantity: Quantity
    equipment_id: Id | None = None


class TransferLine(BaseModel):
    source_warehouse_id: Id
    quantity: Quantity


class StockDecision(BaseModel):
    recommendation: Literal["stock_reservation", "stock_transfer", "procurement", "alternative", "unknown", "escalate"]
    part_id: Id
    demand_quantity: Quantity
    local_coverage: int | None = None
    remote_coverage: int | None = None
    shortfall: int | None = None
    warehouse_id: Id
    lines: list[TransferLine] = Field(default_factory=list)
    alternative_part_id: Id | None = None
    alternative_recommendation: Literal["stock_reservation", "stock_transfer"] | None = None
    approval_required: bool = False


class SearchInput(StrictModel):
    query: ShortText
    plant_id: Id
    equipment_id: Id | None = None
    kinds: list[DocumentKind] | None = Field(None, max_length=4)
    limit: int = Field(default=5, ge=1, le=20)


class Locator(BaseModel):
    page: int | None = None
    section: str | None = None


class Citation(BaseModel):
    document_id: Id
    revision: Id
    title: str
    kind: DocumentKind
    locator: Locator
    snippet: str
    url: str
    data_origin: str


class SearchResult(BaseModel):
    citations: list[Citation]


class Receipt(BaseModel):
    action_id: Id
    record_id: Id
    kind: Kind
    record_status: str
    committed_at: datetime
    record_url: str
    data_origin: str


class WorkflowCorrection(BaseModel):
    previous_version: Version
    replacement_version: Version
    previous_equipment_id: Id
    equipment_id: Id
    reason: str
    turn_id: Id
    count: int
    invalidated_count: int
    invalidated_ids: list[Id]
    playback_stop_ms: int | None = None
    speech_onset_stop_ms: int | None = None
    provider_interrupted: bool = False
    corrected_to_context_ms: int | None = None
    corrected_to_recommendation_ms: int | None = None


class WorkflowEvent(BaseModel):
    kind: str
    occurred_at: datetime
    context_version: Version
    turn_id: Id | None = None


class WorkflowEvidence(BaseModel):
    started_at: datetime
    prepared_at: datetime
    documents: list[Id]
    warehouses: list[Id]
    completed_at: datetime | None = None
    correction: WorkflowCorrection | None = None
    timeline: list[WorkflowEvent] = Field(default_factory=list)


class WorkflowHighlight(WorkflowEvidence):
    action_id: Id
    receipt: Receipt
    duration_ms: int


class Action(BaseModel):
    id: Id
    owner_uid: Id
    kind: Kind
    plant_id: Id
    payload: dict[str, Any]
    payload_hash: str
    status: str
    context_version: int
    session_id: Id | None = None
    approval_required: bool
    expires_at: datetime
    receipt: Receipt | None = None
    failure_code: str | None = None
    data_origin: str
    workflow: WorkflowEvidence | None = None


class Record(BaseModel):
    id: Id
    action_id: Id
    kind: Kind
    plant_id: Id
    status: str
    requested_by: Id
    created_at: datetime
    updated_at: datetime
    payload: dict[str, Any]
    data_origin: str


class AuditEvent(BaseModel):
    event_id: Id
    occurred_at: datetime
    actor_uid: Id
    actor_role: Role
    plant_id: Id
    action_id: Id | None = None
    record_id: Id | None = None
    event_type: str
    outcome: str
    request_id: str
    reason_code: str | None = None


class Dashboard(BaseModel):
    plant_id: Id
    work_order_counts: dict[str, int]
    pending_approval_count: int | None = None
    recent_actions: list[Action]
    equipment_count: int
    active_fault_count: int
    inventory_counts: dict[str, int]
    wow: WorkflowHighlight | None = None


class CatalogEntry(BaseModel):
    id: Id
    name: str


class CatalogPart(CatalogEntry):
    sku: str
    unit: str
    suppliers: list[CatalogEntry]
    equipment_ids: list[Id]
    alternatives: dict[Id, list[Id]]


class Catalog(BaseModel):
    parts: list[CatalogPart]
    warehouses: list[CatalogEntry]


class DocumentSummary(BaseModel):
    document_id: Id
    revision: Id
    title: str
    kind: DocumentKind
    data_origin: str
    url: str


class OpenContext(StrictModel):
    plant_id: Id
    equipment_id: Id


class ReviseContext(StrictModel):
    equipment_id: Id
    context_version: Version
    quantity: Quantity | None = None


class ContextProfile(BaseModel):
    session_id: Id
    context_version: Version
    equipment_id: Id


Item = TypeVar("Item")


class Page(BaseModel, Generic[Item]):
    items: list[Item]
    next_cursor: str | None = None
