# BhashaKarya

**Speak in your language. Turn knowledge into action.**

**Voice-Powered Enterprise Knowledge & Decision Agent**

Built for the [Build with Google Gemini Hackathon](https://hack2skill.com/event/buildwithgemini/).

![React](https://img.shields.io/badge/React-frontend-149ECA) ![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688) ![Firebase](https://img.shields.io/badge/Firebase-local%20emulators-FF9100) ![Gemini Live](https://img.shields.io/badge/Gemini%20Live-native%20audio-4285F4)

## Quick links

| Resource | Link or status |
| --- | --- |
| Hosted frontend, backend API and Swagger | **Pending**. No verified cloud deployment. |
| Local frontend | [Standard app](http://127.0.0.1:5173) · [Isolated voice demo](http://127.0.0.1:5174) |
| Local backend and Swagger | [API health](http://127.0.0.1:8000/health) · [Swagger](http://127.0.0.1:8000/docs) · [Isolated demo Swagger](http://127.0.0.1:8001/docs) |
| Firebase Emulator UI | [Local dashboard](http://127.0.0.1:4000) when using standard mode |
| Demo video | **Pending** · [Demo walkthrough](docs/HACKATHON_DEMO_GUIDE.md) |
| GitHub | [Alokita004/BhashaKarya](https://github.com/Alokita004/BhashaKarya) · Publication pending |
| Project docs | [Architecture](docs/ARCHITECTURE.md) · [Google Cloud rollout plan](docs/GCP_INTEGRATION_PLAN.md) |
| Hackathon | [Build with Google Gemini](https://hack2skill.com/event/buildwithgemini/) |

## The problem

When a machine fails, a frontline technician must identify the asset, find the correct maintenance procedure, check compatible parts across warehouses, and decide whether to reserve, transfer, or procure stock. The evidence often lives in separate manuals, tickets, and inventory or maintenance systems. Switching between tools on the shop floor takes attention and makes it easy to lose context. Language barriers add friction, and finding the right answer still leaves someone to enter, authorize, and track the operational request.

## Our solution

BhashaKarya lets technicians describe a fault through a multilingual voice interface backed by Gemini Live native audio. It retrieves plant-scoped procedures with citations and calls tools that check compatible parts, stock, and maintenance records. Deterministic FastAPI services turn that evidence into a proposed work order, reservation, transfer, or procurement request. The technician confirms the exact proposal, and a supervisor reviews it where policy requires approval. The backend rechecks authorization and current inventory at execution, then returns a receipt and records audit events.

## Key features

| Feature | What it does |
| --- | --- |
| **Bhasha Live** | Conversations with native Gemini audio and a text fallback. Interface options include English, Hindi and Hinglish. |
| **Bhasha Action** | Drafts work orders, reservations, transfers and procurement requests for authorized confirmation and review. |
| **Enterprise RAG** | Retrieves plant-scoped local manuals, SOPs, policies and tickets with source-version and passage citations. |
| **Intelligent barge-in** | Stops playback on qualifying speech, revises equipment context and invalidates obsolete proposals. |
| **Live Agent Activity** | Surfaces workflow events including retrieval, stock checks, proposal preparation and receipt generation. |
| **WOW Moment of the Day** | Shows a completed voice workflow with actual timing, a receipt and a workflow timeline. |
| **Role-based access** | Technicians confirm their requests. Supervisors review eligible requests. Administrator access remains plant-scoped. |

## Architecture

```mermaid
flowchart LR
    Employee["Enterprise employee"] --> UI["React UI · Google Stitch designs"]
    UI -->|"Sign in"| Auth["Firebase Authentication emulator"]
    Auth -->|"ID token"| UI
    UI <-->|"REST + authenticated WebSocket"| API["FastAPI voice gateway and REST API"]
    API <-->|"Native audio and tool calls · Google Gen AI SDK"| Gemini["Gemini Live"]
    API --> Dispatcher["Enterprise tool dispatcher"]
    Dispatcher --> Retrieval["Scoped knowledge retrieval"]
    Dispatcher --> Business["Deterministic business services"]
    Retrieval --> Docs["Versioned local document repository"]
    Business --> DB["Firestore emulator"]
    Business -->|"Proposal"| API
    UI -->|"Confirmation and required supervisor approval"| API
    API -->|"Revalidate and execute"| Business
    DB -->|"Transaction, audit and receipt"| Business
    subgraph Planned["Planned cloud rollout"]
        Hosting["Firebase Hosting"] --> Run["Cloud Run"]
        Run --> Firestore["Cloud Firestore"]
        Run --> Search["Managed enterprise search"]
        Search --> Storage["Cloud Storage"]
        Run --> Controls["Secret Manager · IAM · Cloud Logging"]
    end
```

FastAPI verifies identity and plant access, mediates tool calls and owns the transaction boundary. The Gemini Developer API is opt-in for synthetic demos. The cloud rollout is pending. [Detailed architecture](docs/ARCHITECTURE.md)

## Technology stack

| Layer | Implementation |
| --- | --- |
| UI/UX | Google Stitch design references |
| Frontend | React, TypeScript, Vite, Tailwind CSS tooling and application CSS |
| Backend | Python, FastAPI, Pydantic |
| AI | Google Gemini Live, Google Gen AI SDK, local mock mode |
| Retrieval | Local, manifest-backed document retrieval |
| Communication | REST, authenticated WebSockets, Web Audio API and AudioWorklet |
| Authentication and database | Firebase Auth and Firestore emulators |
| Cloud infrastructure | No verified hosted deployment. See the [rollout plan](docs/GCP_INTEGRATION_PLAN.md). |
| Testing | pytest, Vitest, Testing Library and Playwright with Edge |

## Signature WOW moment

1. A technician reports an overheating alarm on **C-07** and requests one **SP-001** temperature sensor. Gemini calls stock tools and the app prepares a transfer draft.
2. The technician interrupts and corrects the asset to **C-08**. The app stops playback, updates the equipment context and invalidates the obsolete draft.
3. The corrected workflow retrieves a cited procedure and checks compatible stock. The technician gives fresh confirmation and the backend commits a reservation of **two SP-006 units at WH-A-01**.
4. The app returns a persisted receipt and surfaces the measured workflow on Overview.

A separate live verification confirmed that the obsolete C-07 transfer produced no business record. The **80 ms** observation measured the browser interval from the first qualifying synthetic microphone input frame to issuing playback-stop commands. Physical acoustic latency remains unmeasured. [E2E evidence](docs/FINAL_E2E_TEST_REPORT.md) · [Performance evidence](docs/PERFORMANCE_BENCHMARK_REPORT.md)

## Business impact

| Area | What a plant pilot would evaluate |
| --- | --- |
| Employee productivity | Time spent finding a procedure, checking stock and preparing an action |
| Maintenance coordination | Time to a traceable work order or authorized material request |
| Inventory utilization | Local fulfillment, transfers and purchases after compatibility and availability checks |
| Language accessibility | Task completion and correction rates across English, Hindi and Hinglish |
| Accountability | Traceability from source evidence and user approval to a committed receipt |

**Illustrative model, pending plant validation.** At 100 frontline workers, 10,000 eligible monthly tasks and five assumed minutes saved per task, the model yields about **833 hours/month**. With assumed labor value of **₹200/hour** and **₹50,000/month** in operating costs, gross productivity value is **₹1.67 lakh/month**, net modeled benefit is **₹1.17 lakh/month**, and modeled return on operating cost is **233%**. [Evaluation and limitations](docs/BUSINESS_IMPACT_EVALUATION.md)

## Application screenshots

Actual local application captures with synthetic demo data.

| Bhasha Live | Supervisor Approvals |
| --- | --- |
| ![Bhasha Live workspace](docs/assets/bhasha-live.png) | ![Supervisor authorization queue](docs/assets/supervisor-approvals.png) |

<details>
<summary>Technician voice correction and committed receipt</summary>

![C-07 transfer invalidation and C-08 reservation receipt](docs/assets/technician-voice-receipt.png)

</details>

## Quick start on Windows

Use Windows PowerShell with **Git, Python 3.11, Node.js 22.12+, npm and JDK 21+**. Run every block from the repository root. The clone command becomes available once publication is approved.

```powershell
git clone https://github.com/Alokita004/BhashaKarya.git
Set-Location BhashaKarya
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
python -m venv .venv
. ./.venv/Scripts/Activate.ps1
python -m pip install -r requirements-local.txt -r backend/requirements.txt
npm.cmd ci --cache ./.tools/npm-cache
npm.cmd --prefix frontend ci
```

**Terminal 1 · Firebase.** Start the loopback Firestore and Auth emulators and leave this terminal open.

```powershell
& ./scripts/firebase_local.ps1
```

**Terminal 2 · Dataset and API.** The synthetic fixture bundle ships with the project. To regenerate it, run `& ./.venv/Scripts/python.exe scripts/run_dataset_pipeline.py` before seeding.

```powershell
. ./scripts/demo_env.ps1
$null = New-Item -ItemType Directory -Force .tools
if (-not (Test-Path -LiteralPath .tools/demo-password.txt)) {
    & ./.venv/Scripts/python.exe -c "from pathlib import Path; from secrets import token_urlsafe; Path('.tools/demo-password.txt').write_text(token_urlsafe(24), encoding='ascii')"
}
$env:BHASHA_DEMO_PASSWORD = (Get-Content -Raw -LiteralPath .tools/demo-password.txt).Trim()
& ./.venv/Scripts/python.exe scripts/seed_firestore.py
& ./.venv/Scripts/python.exe scripts/seed_auth_users.py
& ./.venv/Scripts/python.exe -m backend.app
```

**Terminal 3 · Frontend.** Start Vite, open the local app and choose a demo account. Use the password generated in `.tools/demo-password.txt`.

```powershell
npm.cmd --prefix frontend run dev
```

Open the [React app](http://127.0.0.1:5173), [FastAPI health endpoint](http://127.0.0.1:8000/health), [Swagger docs](http://127.0.0.1:8000/docs) or [Firebase Emulator UI](http://127.0.0.1:4000). The Firestore fallback omits the Emulator UI. Mock mode works without a Gemini key. For native audio, create a key in [Google AI Studio](https://aistudio.google.com/app/apikey), set `GEMINI_API_KEY` in the ignored backend `.env`, and use the already-seeded emulators with the [isolated startup commands](docs/VOICE_TO_ACTION_WORKFLOWS.md#windows-startup). Set `AGENT_PROVIDER=gemini_live` in the isolated API terminal. Keep the API key server-side. [Setup and Java troubleshooting](docs/LOCAL_SETUP.md) · [Demo script](docs/HACKATHON_DEMO_GUIDE.md)

## Repository structure

```text
frontend/             React app, AudioWorklets and browser tests
backend/              FastAPI API, agent, providers, services and backend tests
datasets/             Synthetic fixtures, knowledge corpus and provenance
scripts/              Dataset, emulator, demo and evaluation tools
tests/                Integration and fixture checks
evaluation-results/   Local verification evidence and collection templates
infrastructure/       Reserved for approved deployment assets
docs/                 Architecture, contracts, demo guides and evidence
firebase.json         Emulator configuration
.env.example          Environment template with empty credential fields
```

## Verification and security

The [P009 test record](evaluation-results/p009/test-runs.json) reports **77 Python tests passed** (10 opt-in skips), **11 frontend tests passed**, **seven standard Edge scenarios passed**, and separate real Gemini Edge passes covering interruption, the exact temperature-sensor correction and a work order. Live transfer runs recorded intermittent provider draft or acknowledgement failures. Physical audio, multilingual interruption, controlled-noise acceptance and external CMMS integration remain open. [Final E2E report](docs/FINAL_E2E_TEST_REPORT.md)

Firebase authenticates the user. FastAPI verifies role and plant, requires explicit confirmation and policy-based supervisor approval, rejects stale context versions, and applies transactional inventory updates, idempotency and audit logging. Credentials stay server-side. [Security model](docs/SECURITY_MODEL.md)

## Documentation and team

[Architecture](docs/ARCHITECTURE.md) · [REST and WebSocket contracts](docs/API_CONTRACT.md) · [Local setup](docs/LOCAL_SETUP.md) · [Google Cloud rollout](docs/GCP_INTEGRATION_PLAN.md) · [Security](docs/SECURITY_MODEL.md) · [Testing](docs/TEST_PLAN.md) · [Demo guide](docs/HACKATHON_DEMO_GUIDE.md)

BhashaKarya project team · Build with Google Gemini Hackathon

**Speak in your language. Turn knowledge into action.**
