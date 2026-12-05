# P009 security verification

| Invariant | Checked evidence |
| --- | --- |
| Session, plant and owner scope | Auth tokens, owner-only context/receipt reads, expired or replayed voice grants and denied cross-plant destination |
| Confirmation and supervisor separation | Unauthorized confirmation and technician review denied. Live and controlled cases enforce fresh confirmation after correction. |
| Terminal state enforcement | Expired, cancelled and obsolete drafts cannot execute. A prior valid commit remains persisted after a later correction. |
| Idempotency and inventory safety | Duplicate confirmation reuses one receipt. Concurrent reservations cannot exceed the available balance. |
| Correction versus confirmation | The overlap test reads the authoritative persisted state and business records regardless of which operation wins. See the run evidence below. |
| Obsolete read tool | A blocked previous-revision tool returns stale after a correction and cannot produce a valid new proposal. |
| Noise and generated speech | The synthetic batch never submits confirmation, and isolated Firestore read-back compares all operational record IDs against the initial fixture. |
| Credential handling | The configured key is checked by exact-match scan against the generated JavaScript and public OpenAPI. Raw PCM and private reasoning are absent from shared evidence. |

Live provider automatic VAD can interrupt a delayed synthetic read-only tool. That standalone probe checks the matching cancellation ID and suppresses the delayed response. The application retains its separate browser-led generation fence and transactional context guards. No cloud IAM, deployment security or external system authorization was tested. [Application model](SECURITY_MODEL.md) · [Provider results](../evaluation-results/p009/provider-tool.json)

In the recorded simultaneous race, confirmation won in both the in-memory store and Firestore. Each returned HTTP 200, persisted exactly one business record, and retained that record after correction advanced the session to revision 1. The complementary controlled correction-first case rejects the old confirmation with `STALE_CONTEXT` and persists zero obsolete records. The live Edge and sensor cases use the same correction-first guard.

P009 verified a fresh WebSocket ticket at the corrected revision and rejected a ticket request using the previous revision. A controlled cancellation message using the real SDK type exercised the gateway's stale-tool activity event. The standalone provider's actual event delivery is separate. The benchmark read-back found zero additions and zero deletions across work orders, reservations, transfers and procurement. [Read-back](../evaluation-results/p009/readback.json)
