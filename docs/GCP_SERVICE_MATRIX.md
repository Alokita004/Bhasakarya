# GCP service matrix

Verified 2026-12-05 for `bhashakarya-hackathon`. An API blocked by `SERVICE_DISABLED` leaves existing resource inventory unknown. A registered site, web app or storage bucket name is independent of deployment.

P010.2 follow-up. Firestore API is enabled and `(default)` is Standard Native in `asia-south1` with delete protection and PITR disabled. The reviewed security rules and index file were deployed with `firebase.cloud.json`. Firebase CLI enabled email/password and the Auth configuration readback reported `IDENTITY_PLATFORM`. No separate upgrade command or billing change was issued. [P010.2 results](P010_2_IMPLEMENTATION_REPORT.md)

P010.7 follow-up. IAM and Secret Manager APIs are enabled. The backend service account has no user-managed keys. `bhashakarya-gemini-api-key` version 1 is enabled with automatic replication and has one direct runtime accessor binding. New-address Firebase signup returned `ADMIN_ONLY_OPERATION`. Cloud Run, Cloud Build, Artifact Registry, Vertex AI and Discovery Engine were not enabled in this phase. [P010.7 evidence](P010_7_IMPLEMENTATION_REPORT.md)

P011.1 follow-up. Cloud Run, Cloud Build and Artifact Registry APIs were enabled. The backend now serves privately in Mumbai with the existing keyless identity and pinned secret. Artifact Registry holds the regional image built by local Docker, and no Cloud Build job ran. Firebase Hosting and the Gemini model remain inactive for this deployment. [Deployment evidence](P011_1_IMPLEMENTATION_REPORT.md)

| Service | Project evidence | Deployment decision and limits |
| --- | --- | --- |
| Cloud Resource Manager / Service Usage | `cloudresourcemanager.googleapis.com` and `serviceusage.googleapis.com` enabled. Project active, number `13979720422`. | Use explicit project flags. API enables are separate approved mutations. |
| Firebase management and Hosting | `firebase.googleapis.com` and `firebasehosting.googleapis.com` enabled. SDK config retrieved for BhashaKarya-Web. Default site `bhashakarya-hackathon` verified and Releases API returned no release. | Global Hosting CDN, one SPA site, bounded transfer. Direct WSS to Cloud Run. Hosting rewrites time out at 60 seconds. [Hosting usage](https://firebase.google.com/docs/hosting/usage-quotas-pricing) |
| Firebase Authentication | `identitytoolkit.googleapis.com` and `securetoken.googleapis.com` enabled. Identity Platform config returned `CONFIGURATION_NOT_FOUND`. | Initialize Firebase Authentication and explicitly approve the provider and demo-account enrollment in P010.2. Check actual sign-in and account quotas after initialization. [Auth limits](https://firebase.google.com/docs/auth/limits) |
| Firestore and Rules | `firestore.googleapis.com` absent and database API returned `SERVICE_DISABLED`. `datastore.googleapis.com` and `firebaserules.googleapis.com` enabled. Existing Firestore databases remain unknown. | Approve Firestore Native in Mumbai, subject to rechecking databases and location constraints. Free standard quota for one eligible database is 1 GiB, 50k reads/day, 20k writes/day, 20k deletes/day and 10 GiB/month outbound. [Regions](https://firebase.google.com/docs/firestore/locations) · [Quotas](https://firebase.google.com/docs/firestore/quotas) |
| Cloud Run | `run.googleapis.com` absent and service list returned `SERVICE_DISABLED`. | Required in P011.1. Mumbai. Published max request timeout 60 min, configured initial 300 s with app limit lower. Check project CPU quota, org policy and concurrency after approval. [Cloud Run quotas](https://docs.cloud.google.com/run/quotas) |
| Build and Artifact Registry | `cloudbuild.googleapis.com` and `artifactregistry.googleapis.com` absent. Listing calls returned `SERVICE_DISABLED`. | Required in P011.1, Mumbai. Check standard build quota and supported builder in project. Small allowlisted build context and a single regional Docker repository. [Build quotas](https://docs.cloud.google.com/build/quotas) · [Artifact Registry quotas](https://docs.cloud.google.com/artifact-registry/quotas) |
| Secret Manager / IAM | `secretmanager.googleapis.com` and `iam.googleapis.com` absent from the enabled listing. Secret inventory returned `SERVICE_DISABLED`. The IAM account listing returned a Firebase Admin SDK account. | Dedicated service identities, single secret and pinned versions. Test actual access before rollout, including denied access to other secrets. [Cloud Run secrets](https://docs.cloud.google.com/run/docs/configuring/services/secrets) |
| Cloud Storage | `storage.googleapis.com` enabled, bucket list printed no rows. SDK metadata advertises `bhashakarya-hackathon.firebasestorage.app`. | Baseline bundles synthetic files. Optional P010.3 provisions a private, region-approved bucket only after verification. [Storage locations](https://cloud.google.com/storage/docs/locations) |
| Gemini Developer API | Local gateway has verified live tests. `generativelanguage.googleapis.com` absent in deployment project. API Keys API disabled and key attribution unavailable. | Preserve the Developer API path on an approved key project. Check current audio model, quota and effective billing in AI Studio, then bind it via Secret Manager before deployment. [Gemini rate limits](https://ai.google.dev/gemini-api/docs/rate-limits) |
| Gemini on Vertex AI | `aiplatform.googleapis.com` absent. | Optional P010.5. Confirm model and audio API tool parity, regional support and quota before enabling or swapping providers. Hosting the gateway in Mumbai does not make model processing regional. [Vertex locations](https://cloud.google.com/vertex-ai/generative-ai/docs/learn/locations) |
| Managed enterprise search | `discoveryengine.googleapis.com` absent. | Optional P010.4. Agent Search documents `global`, `us` and `eu` endpoints. No documented Mumbai data-residency option. Retain the local manifest retriever for the baseline and gate any new residency boundary. [Agent Search locations](https://docs.cloud.google.com/generative-ai-app-builder/docs/locations) |
| Logging and Monitoring | `logging.googleapis.com` and `monitoring.googleapis.com` enabled. | Monitor status, errors and traffic. Bound application logs and avoid sensitive payloads. [Observability limits](https://cloud.google.com/stackdriver/docs/quotas) |

General product limits above come from official documentation. Effective project-specific limits for disabled products remain unverified. Recheck them at the start of the approved phase. Use [the IAM plan](GCP_IAM_PLAN.md) for permissions and [the cost plan](GCP_COST_CONTROL_PLAN.md) for usage assumptions.

## P011.2 current state

| Service | Deployed capability | Verification boundary |
| --- | --- | --- |
| Firebase Hosting | Public HTTPS SPA, exact CSP endpoints and deep-link rewrite | Default site `bhashakarya-hackathon`, with both default domains |
| Cloud Run | Public transport on existing service, mandatory Firebase employee checks for protected routes | `bhashakarya-api-00003-4q6` receives all traffic |
| Managed Firebase Auth | Pre-enrolled email/password accounts | Self-registration and unenrolled or disabled identities denied |
| Managed Firestore | Admin SDK via the dedicated runtime identity | Browser direct reads and writes denied |
| Gemini Live and native WSS | Mock configuration keeps native voice disabled | Paid activation and live protocol verification pending separate approval |

The [P011.2 report](P011_2_IMPLEMENTATION_REPORT.md) records the deployment evidence.
