# BhashaKarya

**Speak in your language. Turn maintenance knowledge into authorized action.**

[Hosted application](https://bhashakarya-hackathon.web.app) · [API health](https://bhashakarya-api-5nxaxf5zsa-el.a.run.app/health) · [Hackathon submission](docs/HACKATHON_SUBMISSION.md) · Demo video pending

The hosted release serves bounded `gemini-4-live` for the recording operator and the dedicated judge account. Single-turn native audio and cited retrieval were verified. The full native interruption-to-receipt path remains unverified. [Final release evidence](docs/FINAL_RELEASE_REPORT.md)

## Judge sign-in

1. Open the [hosted BhashaKarya app](https://bhashakarya-hackathon.web.app) in your browser.
2. Enter the **Work email** and **Password** provided in the private submission portal, then select **Sign in to workspace**.
3. Open **Bhasha Live**, select equipment **C-07**, and choose **Start native voice**. Allow microphone access when prompted.
4. Ask “Find the approved conveyor overheating procedure for C-07 and cite the source.” Select **Finish speaking**, listen to the response, and open a cited source. Select **Disconnect voice** when finished.

The synthetic Plant A Technician account has a persistent cap of 100 upstream Gemini Live attempts. The service admits one Gemini session at a time for at most three minutes. The operator window has priority when open, and Google’s Free-tier quotas also apply.

If voice disconnects or times out, select **C-07** again if needed and choose **Start native voice** to open a fresh session. A closed tab or abandoned session releases its lease on disconnect or expiry. If voice is still busy, reserved, or unavailable, type `C-07 conveyor overheating` and select **Use cited knowledge search**. Results are labeled **Knowledge search (non-Gemini)**. Source documents and authorized equipment, inventory, work orders, and procurement remain accessible under your normal permissions.

## Problem and solution

A technician investigating an equipment fault often has to switch between manuals, maintenance history, inventory and approval screens. Language barriers and changing equipment context make it harder to turn the right evidence into a safe request.

BhashaKarya puts voice and text, cited operating procedures and plant-scoped workflows in one workspace. A technician can check compatible stock and prepare a work order, reservation, transfer or procurement request. FastAPI rechecks the employee role, plant, context revision and inventory at confirmation. Supervisors review actions where policy requires it. Confirmed actions produce an auditable receipt.

## What the demo shows

| Capability | Evidence |
| --- | --- |
| Gemini Live and browser audio | `gemini-4-live` has returned real native audio through Cloud Run and played it in hosted Edge using synthetic microphone input. English audio passed. Hinglish returned speech and maintenance history with recognition and citation limitations. Hindi is supported in the interface and has prior local evaluation. Hosted Hindi and physical microphone performance remain unverified. |
| Grounded maintenance guidance | Bhasha Live shows source revisions and passage locations alongside SOPs, manuals and maintenance history. The knowledge corpus is bundled synthetic content. |
| Interruption and equipment correction | The browser can stop old playback. A corrected revision invalidates the obsolete draft. The repaired C-07 to C-08 flow passed a cloud mock verification with a real Firestore receipt. See the release report for live retest results. |
| Inventory and authorized action | Check plant stock, prepare a request, confirm the current revision, and view the receipt or approval state. Shared admission and idempotent transactions protect against replay. |

The hosted app uses pre-enrolled synthetic Technician, Supervisor and Administrator accounts. The [release report](docs/FINAL_RELEASE_REPORT.md) identifies the serving revision and actual provider. The [three-minute recording guide](docs/FINAL_DEMO_SCRIPT.md) explains how to retrieve the existing demo credentials privately.

## Architecture

```mermaid
flowchart LR
    Employee --> UI[React on Firebase Hosting]
    UI --> Auth[Firebase Authentication]
    UI -->|HTTPS and authenticated WSS| API[FastAPI on Cloud Run]
    API -->|Verify employee and token| Auth
    API -->|Transactions and audit| Data[Managed Firestore]
    API -->|Cited retrieval| Corpus[Bundled synthetic documents]
    API <-->|Native audio and function calls| Gemini[Gemini Live Developer API]
    Secrets[Secret Manager] --> API
```

The browser sends PCM through Web Audio and an AudioWorklet. FastAPI holds the Gemini credential server-side and operates with a keyless Cloud Run identity. Origin-bound, single-use voice tickets and a shared Firestore lease constrain cloud sessions. The model can request tools and prepare drafts. Deterministic business services apply explicit confirmation, scoped authorization, idempotency, inventory revalidation and audit. Firebase clients have no direct access to business documents. [Architecture](docs/ARCHITECTURE.md) · [Security model](docs/SECURITY_MODEL.md) · [API contract](docs/API_CONTRACT.md)

## Run locally on Windows

Install Python, Node.js and the Firebase Emulator prerequisites. The [local setup guide](docs/LOCAL_SETUP.md) covers Java, seeding and optional native voice. Open separate terminals for Firebase, FastAPI and Vite.

```powershell
python -m venv .venv
. ./.venv/Scripts/Activate.ps1
python -m pip install -r requirements-local.txt -r backend/requirements.txt
npm.cmd --prefix frontend ci
```

1. Start the emulators with `./scripts/firebase_local.ps1` using project `demo-bhashakarya`.
2. Dot-source `./scripts/demo_env.ps1`, set `BHASHA_DEMO_PASSWORD` privately, and run `python scripts/seed_firestore.py` and `python scripts/seed_auth_users.py`.
3. Start the API with `python -m backend.app` and the web app with `npm.cmd --prefix frontend run dev`. Open [local app](http://127.0.0.1:5173) or [local Swagger](http://127.0.0.1:8000/docs).

Mock mode needs no Gemini key. To run the native voice path with isolated local fixtures, follow the [voice setup](docs/VOICE_TO_ACTION_WORKFLOWS.md) and keep `GEMINI_API_KEY` in the ignored server `.env`.

## Repository and verification

| Directory | Contents |
| --- | --- |
| `frontend/` | React and TypeScript UI, AudioWorklets, Vitest and Edge tests |
| `backend/` | FastAPI, voice gateway, tools, scoped business services and backend tests |
| `datasets/`, `scripts/` | Synthetic data, documents, fixture generation, deployment and verification scripts |
| `infrastructure/`, `docs/` | Cloud configuration, architecture, evidence and runbooks |

The test baseline includes 105 Python passes with 10 explicit real-provider skips, 11 frontend unit passes, and six hosted Edge checks on the bounded live release. The browser checks did not spend the operator's recording connection. The production build and credential scans passed. [Cloud test evidence](docs/CLOUD_E2E_TEST_REPORT.md)

## Limits and next steps

All plant names, inventory and documents are synthetic. The demo establishes workflow behavior, with no measured production ROI or real shop-floor validation. Physical audio, larger cloud voice workloads and broader multilingual validation remain pilot work. Future scope includes managed document storage and search, external CMMS and ERP connectors, and controlled noise and adoption testing.
