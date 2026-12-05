# Product requirements

## Source review

- The 12-slide [idea submission deck](../references/Idea_Submission_Deck.pdf) is the product baseline. Slides 2–5 describe a hands-busy technician reporting a C-07 over-temperature alarm, citing English-language SOPs and tickets in a spoken Hinglish response, checking inventory, correcting the asset mid-turn, and confirming work-order creation. Slides 6–9 show transcript, evidence, confirmation and receipt, backed by a permissioned gateway. Slides 10–11 present illustrative economics and planned demo evidence. Actual mock database writes and visible timings are part of the demo.
- The [UI reference](../references/Gemini_Style_UI.png) shows a charcoal three-column workspace with a central transcript, wide voice control, and equipment, inventory, and source panels. It illustrates a temperature-sensor transfer. Quantities and identifiers in the reference screens are illustrative.
- [Hackathon_Feedback.txt](../references/Hackathon_Feedback.txt) was empty at Phase 1 review. Apply the priorities captured in [P001](../Prompt.md): shop-floor noise, Hindi/Hinglish, interruption, grounded retrieval, a real write to the demo backend, replaceable integrations, and measured timings. Confirm any additional official feedback when supplied.

## Users and outcomes

| Role | Job to complete |
| --- | --- |
| Technician | Identify an asset by spoken code and plant, review instructions and similar repairs, check warehouse stock, then review and confirm a work order or materials request. |
| Supervisor | Review restricted actions for authorized plants, see evidence and stock implications, approve or reject with a reason, and track outcomes. |
| Administrator | Manage identities, scopes, and integration configuration in later implementation phases. View scoped audit events through authorized screens. |

## MVP requirements

| ID | Requirement | Observable outcome |
| --- | --- | --- |
| PR-01 | Bidirectional native audio for Hindi, English, and Hinglish, interruption and correction, transcript, text fallback and reconnect | C-07 can be corrected to C-08, old playback stops and the UI reflects current context. Failed mic access offers typing. Local fixtures exercise orchestration; native speech quality requires live validation. |
| PR-02 | Identify equipment and read its history, SOPs, manuals, tickets and policies | Read-back includes plant and asset. Source links resolve to authorized document versions and sections. Missing or contradictory evidence triggers clarification or escalation. |
| PR-03 | Warehouse-level availability and deterministic routing | Show availability, age and source. Propose reservation, transfer, approved substitute or procurement by the decision rules. Missing rows and failed reads yield unknown availability. |
| PR-04 | Actual work-order, reservation, transfer request and procurement request writes to the demo backend | Proposal, explicit confirmation, required approval, persisted receipt and status are visible. Restricted actions yield a supervisor queue. |
| PR-05 | Identity, plant scope, replay protection and audit | Unauthorized scope fails, duplicate confirmation yields one outcome, and every execution is traceable to an actor and action. |
| PR-06 | Resilience and evidence | Capture response latency, correction latency and task completion time with outcomes. Recover safely from disconnect, stale stock and dependency failures. |

## Demo journey

| Planned capability | Scope |
| --- | --- |
| Bhasha Live | MVP native audio in English, Hindi and Hinglish, barge-in, transcript and verified asset correction. |
| Bhasha Action | MVP scoped document retrieval, deterministic inventory and confirmed work orders, reservations, transfers and procurement. |
| Live Agent Activity | MVP workspace displays observable backend milestones, verified tool results and persisted receipts. Private reasoning stays outside the UI. |
| Bhasha Vision | Optional camera/nameplate input proposes a candidate asset. Match against scoped equipment and require deliberate user confirmation before replacing context. |
| Bhasha Memory | Optional voice notes become structured knowledge drafts. A scoped supervisor reviews them before publishing a versioned, attributed document. |
| WOW Moment of the Day | Optional Overview feature highlights a completed workflow using actual recorded duration, source/warehouse counts, completed actions and receipt IDs. Show a time saving only with a comparable measured baseline. |


A technician at Plant A reports conveyor C-07 overheating in Hinglish. The assistant resolves the asset, cites relevant guidance and maintenance history, checks the requested sensor against warehouse records, and proposes a work order. After read-back and confirmation the backend persists the work order and returns its ID. Show the materials proposal independently so a stock conflict never implies the work order failed. Include Plant B and Plant C in stock lookup within policy scope. Demonstrate a correction before confirmation and a restricted transfer or procurement approval. The deck’s supervisor-approved knowledge contributions are a stretch goal.

## Measurement

Log scenario, locale, noise category, completion outcome, and timings defined in the [test plan](TEST_PLAN.md). Label demo data and provider mode in the UI, receipts, and metric reports. Capture an operational baseline only when authorized plant observations are available. The deck’s time savings, cost estimate and ROI are illustrative model inputs.
