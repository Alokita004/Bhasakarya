# Voice streaming protocol

The existing ticket, Origin and authenticated WebSocket requirements apply to both `push_to_talk` and `barge_in`. Use `session.start` to select the mode. Use `input.start`, ordered PCM frames, and `input.end` for ordinary input. [API contract](API_CONTRACT.md#real-time-voice)

In acoustic mode the browser sends `input.barge` for the current generation with measured local playback stop timing. It has already stopped and suppressed that generation. The server messages may include `playback.stop` and `provider.interrupted`, followed by `input.ready` with the next generation. The new generation starts its own input at PCM sequence zero. The gateway uses a short bounded upstream interruption wait before opening the next audio turn. A provider interruption event only appears when the SDK reports one.

`context.updated` carries scoped equipment, new revision and invalidated IDs. The browser applies it before accepting frames tagged with that revision. Turn ID, generation and revision accompany scoped activity, citations, stock, proposals and audio. Recovery retrieves the authoritative session with `GET /api/v1/contexts/{session_id}`. Proposals stay non-actionable while conversational input is pending.

P009 adds optional elapsed-time fields. `input.ready.upstream_open_ms` measures Gemini slot wait and session opening with the server monotonic clock. `agent.activity.tool_ms` carries a bounded list of per-dispatch elapsed milliseconds for that turn. Use the separately measured browser clock for playback cancellation.
