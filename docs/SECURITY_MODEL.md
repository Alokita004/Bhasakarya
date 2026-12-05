# Security model

## Trust boundaries

The browser is untrusted. Firebase authenticates the user. FastAPI verifies Firebase token signature and audience for the selected project, expiry and revocation as appropriate, then resolves the active employee role and plant assignments from Firestore. The server enforces authorization for every read and transition, including on WebSocket tool calls. It refreshes identity and plant scope at commit. A claimed role in the client, model output, or a document has no authority. Use direct Firebase client access for authentication only. Firestore client rules will deny business collection access. The Admin SDK bypasses rules, so backend policy and IAM are independent requirements.

| Permission | Technician | Supervisor | Administrator |
| --- | --- | --- | --- |
| Operational reads | Assigned plants and permitted sourcing summaries | Assigned plants and permitted sourcing summaries | Assigned plants with explicit read scope |
| Propose/confirm | Own scoped actions only | Own scoped actions only | Own scoped actions only |
| Approve or reject | No | Assigned plant and permitted routes, distinct requester | No implicit override |
| Audit | Own receipt and action status | Plant-scoped audit | Plant-scoped audit |
| Manage identities and configuration | No | No | Planned separate administrative surface and explicit audited permission |

A technician may propose material sourcing from an approved warehouse route without general access to that remote plant. For the MVP all transfers and procurement, substitute selection, and critical work orders require supervisor approval. Routine and high-priority work orders and local reservations require confirmation and plant authorization. Verify the supervisor's relevant route entitlement at review, and revalidate the original requester's scope before executing. Cross-plant disclosure is limited to approved aggregate or warehouse availability needed for the request. Resolve applicable restrictions from server policy, never from model text.

## Threats and controls

| Threat | Required mitigation |
| --- | --- |
| Direct record access or stale role | Verify identity and resource scope on each call. Conceal protected record existence where appropriate. Reauthorize immediately before writing. |
| Prompt injection in documents or audio | Treat sources as evidence fields with provenance, use scoped retrieval first, isolate passage text from tool/system instructions, validate typed intent fields and cross-references server-side. Only the authenticated confirmation/approval service can execute. Render snippets as text and validate download targets. |
| Wrong asset or duplicate execution | Bind read-back to normalized payload hash, actor and session revision. Serialize correction and confirmation via authoritative context revision. Enforce expiry, idempotency and atomic stock checks. |
| Cross-site socket or token leakage | Allowlist browser origins, use short-lived single-use WebSocket tickets and WSS in cloud. Never log tokens or credentials. Bind each ticket to the requesting actor and scope. |
| Unsafe fallback or stale provider | Fail closed on absent local emulators and reject mismatched selector/project settings at startup. Return explicit unknown/unavailable states. |
| Overload and abuse | Bound request sizes, search results, audio duration and concurrency. Enforce rate limits by user and origin and disconnect idle or unauthenticated sockets. |
| Data disclosure and record tampering | Minimize audio and transcript retention, avoid logging secrets or raw evidence, restrict storage access, and keep append-only application audit events. Separate deployment and runtime privileges. |

## Action protocol

The backend derives the normalized draft and records provenance. The user explicitly confirms the same payload after read-back. A supervisor reviews the exact confirmed draft for restricted actions. Execution checks current role, scope, context where applicable, policy and stock. Cancellation, approval, correction and confirmation compete through guarded state transitions. New input suspends confirmation of the current voice draft until the relevant context is resolved, including drafts that would later require approval. Terminal outcomes and actor, resource, request ID, timestamp and sanitized reason code go to audit. The client reports committed success only after receipt. A connector with an unknown result stays pending reconciliation.

## Data handling

Audio streams in memory by default. Keep transcript ephemeral unless a future authorized retention policy permits persistence. Store only information needed for action integrity and audit. Never include secrets, raw audio or raw transcripts in Cloud Logging or diagnostic events. Apply short expiry for tickets and voice sessions and document purge/replay windows. Set production retention and access review with the enterprise owner before onboarding real records.

The local native gateway binds a one-use ticket to the exact permitted browser origin, employee, session, plant, revision and verified token expiry. It validates each frame and publishes only sanitized transport errors. The synthetic demo sends microphone audio to Gemini after the user starts voice. Explicit proposal opt-in is scoped to one turn. Voice input cannot confirm an action, and the normal confirmation endpoint rejects new confirmations while its input guard is active.

P008.4 reads acknowledgement facts from the authenticated action scope and checks the matching persisted business record before describing a commit. The acknowledgement session has no tools. Quantity correction advances the same authoritative revision as equipment changes. Drafts remain idempotent, and concurrent callers cannot prepare two active voice drafts for the same revision. Dashboard timing is scoped to permitted records and excludes raw audio and transcripts.

P008.5 binds corrections to the active authenticated input and verifies spoken identifiers against the ephemeral Gemini transcript. Local destinations are resolved in the existing plant; inter-plant changes require verified plant scope and a new selected conversation. Context changes and previous draft invalidation occur atomically. Late tool work is checked against its original revision. Confirmation remains a separate authenticated operation. The timeline stores application events, version numbers and measured intervals. Audio pre-roll is transient.
