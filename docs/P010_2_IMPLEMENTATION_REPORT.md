# P010.2 managed Firestore and Firebase Authentication

**2026-12-05 · READY FOR P010.7**

Implemented and verified the managed Firestore and Firebase Auth path for `bhashakarya-hackathon` (project number `13979720422`). The existing emulator path remains in place. This phase did not deploy an application or change IAM.

## Cloud resources and configuration

| Resource | Verified result |
| --- | --- |
| Cloud project and account | Target project number matched before enablement. The existing authenticated CLI and workstation ADC were used. Billing linkage returned enabled both before and after the approved work. |
| Firestore | Enabled `firestore.googleapis.com`, waited for propagation, then listed zero databases. Created only `(default)`, Standard edition, Native mode, Mumbai `asia-south1`, pessimistic concurrency, delete protection enabled and PITR disabled. The response marked the database eligible for free quota. No backup was configured. |
| ADC data path | Created and read back `deployment_checks/p010-2`, an explicit synthetic verification marker outside the business fixture counts. Subsequent verification preserved it. Cloud FastAPI readiness returned HTTP 200 with actual managed providers. |
| Firebase Authentication | Firebase CLI 15.38.1 configured email/password for the existing web app/project. REST verified password required, anonymous and phone disabled and no enabled federated providers found. The first-time CLI setup produced an Auth configuration reporting `IDENTITY_PLATFORM`. No separate Identity Platform upgrade command, billing upgrade or IAM change was issued. Check this subtype's usage and pricing before broader rollout. [Firebase CLI provider configuration](https://firebase.google.com/docs/auth/configure-providers-cli) · [Auth pricing tiers](https://firebase.google.com/docs/auth#firebase-authentication-with-identity-platform) |
| Public signup | Set only `client.permissions.disabledUserSignup` using the documented Auth config API. PATCH returned HTTP 200 and readback showed `true`. A client signup request for an existing email returned HTTP 400 `EMAIL_EXISTS`. This confirms the duplicate was rejected and does not separately exercise a fresh-address signup. No fourth account was created for this test. [Auth config reference](https://docs.cloud.google.com/identity-platform/docs/reference/rest/v2/Config) |
| Firestore Rules and indexes | The reviewed deny-all Firestore client rules compiled and deployed through `firebase.cloud.json`. All **10** existing composite definitions deployed and reported `READY`. A Firebase-authenticated direct GET and a safely preconditioned PATCH were both denied with HTTP 403. |
| Explicit environment isolation | Local runs use original loopback configs and data. Managed mode requires the exact GCP, Google Cloud and Firebase project settings, fails on emulator environment variables or incompatible providers, uses ADC, and runs bundled synthetic knowledge with mock AI. The cloud web build configuration accepts the verified Firebase app and requires a non-loopback HTTPS API origin. |

## Demo accounts and access

| Cloud UID | Verified role | Result |
| --- | --- | --- |
| `demo-a-01` | Technician | Email/password login and verified profile. Approval queue and Plant B equipment reads denied. |
| `demo-a-04` | Supervisor | Email/password login, verified profile and authorized Plant A review queue. |
| `demo-a-05` | Administrator | Email/password login and verified profile. Supervisor-only approval queue denied. |

Firebase Admin SDK created exactly three accounts. Each has a distinct generated password protected by current-user Windows DPAPI in the ignored `.tools/cloud-demo-credentials/` directory. The original creation set email verification to false. Repeats verified the UID and email rather than resetting passwords. Fifteen fixture employee profiles remain for integrity. Only the three provisioned profiles are active in the cloud fixture. The 12 other profiles have no cloud login. An inactive-employee test verifies the backend refuses to load even an administrator profile when `active=false`.

Before employee seeding, a valid Firebase login made protected reads and attempted a context operation. The service returned 403 in all cases. A wrong password was rejected by Firebase. After seeding, the same UID was resolved through the active employee document and authorized scope. The model has no permission-assignment tool or account-provisioning path.

## Fixture counts and repeatability

The dry run validated **958** fixture IDs and all existing references without network requests. The first cloud seed created and read back 958 documents across 18 collections. The repeat verified the same IDs and counts, created **zero** documents and compared every pre-existing document before and after. It preserved inventory, timestamps and all business records. The approved seed uses create-only writes. Initial inventory observations use seed-time UTC and are preserved on repeats.

| Collections | Verified counts |
| --- | --- |
| Reference | Plants 3 · Warehouses 6 · Equipment 20 · Parts 50 · Suppliers 10 · Supplier parts 100 |
| Employee and inventory | Employees 15 · Inventory 300 · Equipment parts 60 · Compatible parts 15 |
| Knowledge and maintenance | Knowledge documents 120 · Maintenance tickets 100 |
| Business workflows | Pending actions 55 · Work orders 30 · Transfers 10 · Procurement 10 · Reservations 4 · Audit logs 50 |

The managed API found C-07 and C-08, and reported **0 SP-001** and **5 SP-006** available at WH-A-01. Approval workflow metadata lives in the existing pending-action and audit records. The seed did not add new approval collections or execute a new business transaction.

## Commands and regression evidence

Commands below use the existing CLI installations. The Cloud SDK was invoked by its installed Windows path where needed. Provisioning commands are recorded for reproducibility. Recheck the target and reuse resources on later runs.

```powershell
gcloud services enable firestore.googleapis.com --project=bhashakarya-hackathon
gcloud firestore databases list --project=bhashakarya-hackathon --format=json
gcloud firestore databases create --database='(default)' --location=asia-south1 --edition=standard --type=firestore-native --delete-protection --project=bhashakarya-hackathon
gcloud firestore databases describe --database='(default)' --project=bhashakarya-hackathon
firebase deploy --only auth --config firebase.cloud.json --project bhashakarya-hackathon --non-interactive
firebase deploy --only 'firestore:rules,firestore:indexes' --config firebase.cloud.json --project bhashakarya-hackathon --non-interactive
gcloud firestore indexes composite list --database='(default)' --project=bhashakarya-hackathon
python scripts/seed_cloud.py --cloud --project bhashakarya-hackathon --dry-run
python scripts/seed_cloud.py --cloud --project bhashakarya-hackathon --auth-only
python scripts/verify_cloud.py --project bhashakarya-hackathon --stage unlisted
python scripts/seed_cloud.py --cloud --project bhashakarya-hackathon
# The same cloud seed command was run again to verify zero creates.
python scripts/verify_cloud.py --project bhashakarya-hackathon --stage seeded
```

- Python regression against the original local emulators and in-memory harness **88 passed, 10 opt-in skips**, with one dependency deprecation warning.
- Vitest **11 passed**. Vite production build passed after correcting cloud configuration type narrowing.
- The managed verifier exercised Firebase and Google API calls with real credentials and FastAPI in-process. No public frontend, Cloud Run or cloud Gemini verification was attempted.
- Security checks scanned pending source and documentation with full redaction. Secrets, DPAPI blobs and emulator artifacts remain excluded from Git.

## Changed project files

- Runtime `backend/app/config.py`, `backend/app/db/repository.py` and `backend/app/security/identity.py`.
- Web configuration and mode labels in `frontend/src/services/config.ts`, `frontend/src/services/firebase.ts`, `frontend/src/pages/Login.tsx`, `frontend/src/pages/Settings.tsx` and `frontend/src/components/layout/Shell.tsx`.
- Separate environment templates `.env.cloud.example` and `frontend/.env.cloud.example`, and scoped deployment configuration `firebase.cloud.json`. Original emulator config, rules, indexes and fixture files were preserved.
- Managed seed and verification `scripts/seed_cloud.py`, `scripts/cloud_demo_credentials.py`, `scripts/verify_cloud.py` and `tests/test_cloud_config.py`.
- Updated deployment, service, IAM and cost plans, architecture decisions, database schema, API contract, progress tracker and the appended prompt archive.

## Costs and next approval

One free-quota-eligible database and 958 synthetic fixtures were added. The create-only seed, two read-back passes and verification traffic used a few thousand Firestore reads and about 959 writes including the marker. Three Auth users signed in during the checks. No measured billing charge is available. The ₹5,000 budget remains an alert threshold. [Cost details](GCP_COST_CONTROL_PLAN.md)

Authorize P010.7 separately before creating runtime identities, Secret Manager resources or modifying IAM. Later phases still need a hosted frontend/backend, verified Gemini key ownership and billing, shared voice tickets and the real cloud C-07 → C-08 execution and interruption test. [Deployment plan](GCP_DEPLOYMENT_PLAN.md) · [IAM plan](GCP_IAM_PLAN.md)
