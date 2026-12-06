# BhashaKarya — Voice-powered maintenance knowledge and authorized action

**Short description**

BhashaKarya helps shop-floor teams ask maintenance questions in English, Hindi or Hinglish, find cited procedures and stock, and turn that evidence into explicitly authorized work orders and inventory requests.

**Problem and solution**

Operators often have to switch between maintenance manuals, tickets, warehouse stock and approval systems while investigating faults. Important equipment details can change mid-conversation, and vocabulary or interface language can slow down the search. BhashaKarya combines an equipment-aware voice workspace, source citations, plant-scoped inventory and draft workflows. The application preserves evidence and records the result of each authorized transition.

**Innovation**

Gemini Live can call scoped maintenance and inventory tools while the technician talks. The voice gateway can interrupt playback, reopen the corrected input, and reject delayed output. Corrections invalidate older drafts by changing the authoritative context revision. FastAPI requires a fresh explicit confirmation, enforces role and plant rules and uses idempotent Firestore transactions for action execution. Supervisors independently review applicable requests.

**Google technology**

React and Web Audio run on Firebase Hosting. Firebase Authentication provides employee identity. FastAPI on Cloud Run verifies employee scope and passes native audio and tool messages to the Gemini Live Developer API. Cloud Firestore stores managed business state. Secret Manager supplies the existing server-side key to the dedicated Cloud Run runtime identity. Knowledge retrieval uses bundled synthetic SOPs, manuals and maintenance history. [Architecture diagram](../README.md#architecture)

**Verified features**

Managed employee sign-in, dashboard, maintenance and inventory data, knowledge citations, work-order receipts, scoped approval queues, pending-action invalidation, and duplicate prevention passed cloud tests. Prior controlled Gemini trials returned real native audio and played it in hosted Edge. See the final release report for the exact serving mode and separate results for cloud mock correction, live trials and physical audio. [Release evidence](FINAL_RELEASE_REPORT.md)

| Submission field | Link |
| --- | --- |
| Deployment | [BhashaKarya](https://bhashakarya-hackathon.web.app) |
| Source | [Alokita004/Bhasakarya](https://github.com/Alokita004/Bhasakarya) |
| Demo video | Link pending recording |

**Expected impact and pilot limits**

The expected benefit is less time spent switching tools and fewer untraceable or stale maintenance requests. A pilot should measure time to locate a valid source, correction and completion rates, approval turnaround, and operator effort. The current dataset and verification records are synthetic. The project claims no measured ROI, production adoption or noisy shop-floor performance. Future work includes physical audio testing, multilingual evaluation, managed document retrieval and integration with actual maintenance and inventory systems. [Business impact evaluation](BUSINESS_IMPACT_EVALUATION.md)
