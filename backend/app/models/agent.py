"""Backend-owned conversation and observable text-agent outcomes."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, StrictBool

from .contracts import Action, Citation, ContextProfile, Id, ShortText, StockDecision, StockRow, StrictModel, Version

Locale = Literal["en-IN", "hi-IN", "hinglish"]


class AgentInput(StrictModel):
    context_version: Version
    turn_id: UUID
    text: ShortText
    locale: Locale = "en-IN"
    allow_proposal: StrictBool = False


class AgentEvent(BaseModel):
    kind: Literal["equipment_identified", "knowledge_retrieved", "inventory_checked", "recommendation_generated",
                  "action_prepared", "confirmation_required", "context_corrected", "action_invalidated",
                  "request_status_checked", "pending_actions_read", "user_request_received", "operation_failed",
                  "interruption_detected", "playback_cancelled", "corrected_utterance_received",
                  "stale_tool_result_discarded", "action_cancelled"]
    occurred_at: datetime
    context_version: Version
    tool: str | None = None
    action_id: Id | None = None
    code: str | None = None


class AgentResult(BaseModel):
    provider: Literal["mock", "gemini_live"]
    context_version: Version
    message: str
    events: list[AgentEvent]
    citations: list[Citation]
    inventory: list[StockRow]
    observations: list[dict[str, Any]]
    decision: StockDecision | None = None
    proposal: Action | None = None
    error_code: str | None = None


class AgentConfiguration(BaseModel):
    provider: Literal["mock", "gemini_live"]
    voice_enabled: bool


class ContextChange(ContextProfile):
    events: list[AgentEvent]
