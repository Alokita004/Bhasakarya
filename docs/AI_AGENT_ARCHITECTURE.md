# P008.2 enterprise text agent

An authenticated browser opens a plant-scoped equipment context and calls `POST /api/v1/contexts/{session_id}/agent-turns`. `EnterpriseAgent` resolves the equipment and loads the current revision using `Contexts`. `AgentTools` rechecks identity, ownership, plant and revision before and after dispatch. The existing knowledge, inventory, catalog, and action services remain authoritative. Gemini has access to the declared tools through the server-side SDK session.

```mermaid
flowchart LR
  UI[React Bhasha Live] -->|Firebase bearer and context revision| Turn[FastAPI agent turn]
  Turn --> Agent[EnterpriseAgent]
  Agent --> Provider[Explicit mock or Gemini Live provider]
  Provider --> Tools[Typed tool dispatcher]
  Tools --> Services[Scoped knowledge, catalog, stock and proposal services]
  Services --> Store[(Firestore emulator)]
  Agent -->|Verified tool results and events| UI
  UI -->|Explicit owner confirmation or supervisor review| Action[Existing action API]
  Action -->|Atomic execution, audit and receipt| Store
```

## Provider selection

`AGENT_PROVIDER=mock` is the default. It exercises a small deterministic set of equipment, citation and stock reads. `AGENT_PROVIDER=gemini_live` explicitly selects the Developer API in the local `demo-bhashakarya` runtime. It requires a saved `GEMINI_API_KEY` and defaults to `gemini-4-live`. `GEMINI_MODEL` can override the model. The browser chooses whether to use the selected agent for the current conversation. Model prompts and tool results for an opted-in Gemini turn may leave the local machine. Use synthetic demo text. The dispatcher and provider return explicit failures, with no provider fallback. `AI_PROVIDER=mock` remains the local voice/runtime selector for future phases.

Gemini orchestrates tools with blocking calls. Its audio output is discarded during this text stage. `AgentResult` contains backend-projected citations, stock observations, decisions, proposal state and localized status text. Tool failures appear as typed events. Logs and API responses carry no provider transcripts, hidden reasoning or raw provider exceptions. The server supplies English, Hindi or Hinglish status text from the client locale. Qualitative language testing remains pending.

The P008.3 voice gateway reuses the same provider setup and tool dispatcher. Its separate WebSocket streams the explicitly requested voice session and sends transcripts to the browser without persisting them. [Native voice report](P008_3_VOICE_REPORT.md)

P008.4 carries measured workflow evidence from the spoken turn into the same pending action. Commit adds the completion timestamp, receipt and application milestones in the original transaction. Scoped status queries can resolve actual action or record IDs or the employee's recent work by kind. Gemini speaks acknowledgements in a separate short, tool-free session based on backend-verified outcomes. [Voice workflows](VOICE_TO_ACTION_WORKFLOWS.md)

## Authority and context

The model receives verified equipment and scoped part/warehouse information. User, role, plant, session ID and context revision come from the authenticated server context. Stock recommendations reuse deterministic service policy. Published knowledge contains verified document IDs, revisions, snippets and links. The app renders them as data. External tool calls are restricted to synthetic records.

The browser can explicitly allow one draft for the current turn. A stable key derived from session, revision and turn ID prevents retry from creating a second operation. The existing proposal service validates the business input inside its transaction. Confirming a draft, cancelling it, correcting equipment and reviewing a restricted action use the authenticated REST controls. Only successful operational transactions produce receipts. The persisted `audit_logs` timeline shows actual action execution, while per-turn activity shows tool outcomes and failures.

Equipment correction advances the revision, clears stored agent context and emits `context_corrected` and any `action_invalidated` events. Revision-bound reads and writes fail closed after a correction. A final transactional check prevents a late turn from storing evidence or presenting an action for an obsolete revision. The session stores the last selected locale, part/quantity and cited document identifiers. Conversation text is not persisted by this layer.

See the [tool registry](GEMINI_TOOL_REGISTRY.md), [API contract](API_CONTRACT.md#enterprise-text-agent) and [implementation report](P008_2_IMPLEMENTATION_REPORT.md).
