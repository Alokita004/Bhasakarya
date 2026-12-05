# Development roadmap

Each phase needs explicit initiation. [Prompt archive](../Prompt.md) · [Progress tracker](PROGRESS_TRACKER.md)

| Phase | Deliverable and exit evidence | Main dependency |
| --- | --- | --- |
| P001 | Reference review, repository scaffold and consistent design contracts | Existing references and local tools |
| P002 | Validated reproducible synthetic dataset and cited knowledge files for C-07, C-08 and inventory branches | Schema and dataset guide |
| P003 | Pinned emulator tooling, demo Auth personas, rules, indexes and repeatable Firestore import | P002, Firebase CLI and JDK 21 baseline |
| P004 | FastAPI config, identity, scoped read endpoints, error model and adapters | P003 |
| P005 | Deterministic stock logic, work orders, reservation, transfers/procurement, approval and audit tests | P004 |
| P006 | BhashaKarya workspace, components, themes, role views and accessible confirmation UX | API contract, can use static fixtures |
| P007 | Text-led equipment context and workflow integration with real emulator writes and visible receipts | P005 and P006 |
| P008 | Voice protocol, mock streaming and barge-in first. Gemini Live native audio and agent verification after cloud access. | P007, cloud access for live provider |
| P009 | Regression suite and timed demo evidence. Run native audio evaluation after live-provider access. | P007 for local, P008 for cloud |
| P010 | Staging Firebase, Firestore, Gemini Enterprise/Discovery Engine, storage, IAM and observability integration | Billing/setup, authorization and cloud access |
| P011 | Deployment validation and hackathon demo/submission artifacts | P009/P010 and deployment authorization |

Prioritize the C-07 work-order vertical slice, then exercise stock routing, approval and the C-08 correction path. Capture access and quality evidence iteratively. Schedule plant baseline measurement only with authorized operational access.

P004–P008 prioritize Bhasha Action, Bhasha Live and observable Live Agent Activity. Gate Bhasha Vision, Bhasha Memory and the daily Overview highlight as optional extensions after the C-07 workflow is reliable.
