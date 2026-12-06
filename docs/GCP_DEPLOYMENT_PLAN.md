# GCP deployment plan

## Target and region

P010.2 created the approved Standard Native `(default)` Firestore database in Mumbai with delete protection, after a successful empty inventory. Firebase CLI configured email/password authentication. See the [P010.2 implementation report](P010_2_IMPLEMENTATION_REPORT.md) for account and data verification.

P010.7 prepared the dedicated keyless backend service account and pinned `GEMINI_API_KEY` to `bhashakarya-gemini-api-key:1` for future Cloud Run integration. The first revision template starts with mock AI. Gemini key ownership remains unresolved, and runtime access must be tested on the attached service account in P011.1. [Runtime security evidence](P010_7_IMPLEMENTATION_REPORT.md)

P011.1 established private rollback revision `bhashakarya-api-00001-l8z` in Mumbai. P011.2 published the application on Firebase Hosting and enabled public transport to the existing API with mandatory employee authentication. [P011.1 implementation report](P011_1_IMPLEMENTATION_REPORT.md) · [Current deployment record](#p0112-deployment-record)

Use only `bhashakarya-hackathon` for cloud work. Preserve the separate `demo-bhashakarya` emulator project and its fixtures. Choose Mumbai (`asia-south1`) for Cloud Run, the Firestore Native database and Artifact Registry, subject to confirming available locations and explicit approval before selecting the database location. Mumbai is close to the intended India audience and colocates API transactions with data. Firebase Hosting uses a global CDN. The Gemini Developer API is a separate endpoint and does not inherit Mumbai data residency. Use only synthetic content for the public demo. [Firestore locations](https://firebase.google.com/docs/firestore/locations) · [Cloud Run pricing regions](https://cloud.google.com/run/pricing) · [Firebase locations](https://firebase.google.com/docs/projects/locations)

Serve a Vite build from Firebase Hosting. The browser sends HTTPS API requests and opens WSS directly to Cloud Run. An HTTPS page enables microphone access. Hosting rewrites have a 60-second request limit. Cloud Run WebSockets use the service request timeout and require reconnect handling. Exact CORS origins and socket-origin checks must match the configured Hosting origins, including any explicitly approved preview origin. Use the deployed URL returned by Cloud Run. [Cloud Run WebSockets](https://docs.cloud.google.com/run/docs/triggering/websockets) · [Hosting rewrites](https://firebase.google.com/docs/hosting/cloud-run)

The owner reported a December 6, 2026 submission date. Gate the hosted demonstration on the baseline cloud E2E pass and preserve the already verified local recording path if the hosted checks do not pass in time. Optional platform and enterprise integrations can follow the baseline.

## Environment contract

| Concern | Local | Cloud demo |
| --- | --- | --- |
| Targets | `APP_MODE=local` and `APP_ENV=local`, demo Firebase project, loopback ports and anonymous emulator SDK credentials | `APP_MODE=cloud` and `APP_ENV=cloud`, matching `GOOGLE_CLOUD_PROJECT`, `GCP_PROJECT_ID` and `FIREBASE_PROJECT_ID`. Firestore explicitly uses Native `(default)` and attached ADC. Reject emulator env values, local addresses, personal ADC files and demo project IDs. |
| Authentication | Current Auth emulator and synthetic demo accounts | Cloud Firebase Web app SDK config in `VITE_FIREBASE_*`, no emulator connection. Compare verified Firebase issuer, audience, expiry and revoked or disabled state. Resolve the employee by verified UID on every protected request and recheck before commitment. |
| Configuration | Keep `firebase.json`, `.firebaserc`, local `.env` and local commands intact | Create versioned non-secret cloud templates in future phases. Use separate `firebase.cloud.json`, build mode, and explicit `--project`. Set `VITE_APP_MODE=cloud` and an HTTPS `VITE_BACKEND_URL`. Allowlist build-time public settings. |
| FastAPI | Existing loopback binding and server settings | Bind `0.0.0.0` and the platform `PORT`. Inject the runtime identity and versioned secret. Configure exact Hosting origins, startup/readiness checks and one worker initially. |
| Knowledge/AI | Existing local manifest retrieval, mock by default, native demo opt-in | Package the existing versioned **synthetic** documents, preserve citations and auth scope and reuse the Gemini Developer API adapter after explicit cloud acceptance. Use `AGENT_PROVIDER=gemini_live` with an approved server-side key. Cloud Storage, managed search and Vertex are later choices. |

### Auth and seeding

The local scripts remain emulator-only. `scripts/seed_cloud.py --cloud --project bhashakarya-hackathon --dry-run` validates the fixture bundle without network activity. The live command uses ADC and the approved default database. It reads existing records, creates missing IDs, verifies every imported ID and rejects conflicting employee scope. Initial cloud inventory observations use the actual seed time. Repeats preserve existing observation timestamps and quantities. The credential vault under `.tools/cloud-demo-credentials` uses Windows user-bound DPAPI.

Cloud Auth identities are provisioned only for `demo-a-01`, `demo-a-04` and `demo-a-05`. The Admin SDK verifies each deterministic UID and email first, so existing fixture references remain valid. Other historical employee profiles in the cloud dataset stay inactive. Keep the original local users and credentials. Backend employee allowlisting remains authoritative even for verified Firebase tokens. Firestore client rules deny all access and backend services enforce scoped transactions independently of the rules.

### Voice and business execution

Before public access, persist short-lived ticket digests and atomic single-use claims in Firestore or another approved shared store. Bind each claim to the exact browser origin, session, verified UID, plant, expiry and context version. Track active voice sessions with bounded leases and close on expiry. An instance cap reduces exposure but provides no guarantee that ticket creation and consumption hit the same process. Keep Firestore authoritative for context revisions, pending actions, idempotency and receipts. Reconnect through a fresh ticket, and require a fresh explicit confirmation following correction. Add per-user quotas and a Gemini-disable switch with an authorized text fallback. [Current voice protocol](VOICE_STREAMING_PROTOCOL.md) · [Security model](SECURITY_MODEL.md)

## Phase order and exit checks

| Phase | Work and acceptance evidence |
| --- | --- |
| P010.1 | Read-only account, APIs, resources, privileges, service costing and configuration audit. Document unknowns and obtain permission for the next phase. |
| P010.2 | Approve database region and explicit API enablement. Confirm whether the database exists after enabling its API, then reuse a compatible database or create one with approval. Initialize Firebase Auth if needed. Implement scoped cloud adapters and guarded seed. Prove cloud UID mapping, deny-all direct client behavior, invalid token rejection and idempotent re-seed. Run local regression. |
| P010.7 | Approve dedicated deployer/build/runtime identities and Secret Manager. Verify runtime allowed and denied decisions, key project and model eligibility, no emulator env and approved public gateway design. Confirm a credential rotation and emergency-disable path. |
| P011.1 | Build an immutable image in Mumbai and deploy Cloud Run. Validate startup, data/Auth readiness, exact HTTPS/WSS origins, timeout/reconnect behavior, capabilities without socket affinity, request IDs and rollback plan. |
| P011.2 | Build the cloud frontend, deploy a preview then promote only after verified Auth and HTTPS/WSS. Use a dedicated config, SPA rewrite and selected Hosting site. Verify no emulator fallback, loopback URLs or server key in output. |
| Baseline cloud E2E | Sign in as all three roles. Exercise authorized and denied actions, no-op retries, stock-race handling, work order and reviewed transfer/procurement. Run C-07/SP-001 → C-08/SP-006. Check obsolete draft cannot commit, two units at WH-A-01 commit once and receipt appears in WOW with evidence. Capture logs with identifiers only. |
| P010.3 | Optional private Storage. Enable uniform access and public access prevention, keep immutable versions, verify checksum/citation plus authorized read and denied cross-plant retrieval. |
| P010.4 | Optional Discovery Engine evaluation. Measure scoped retrieval, citations, ACL and cost, review approved location, keep baseline retriever as explicit alternative. |
| P010.5 | Compare the Developer API with Vertex native audio using the same tool and interruption regression. Switch only after the approved model, regions, quotas, cost and reliability pass. |
| P010.6 | External CMMS/inventory only when authorized real interfaces exist. Verify idempotency, retries, reconciliation, access and auditable dry run. |
| P011.3 | Final hosted smoke, reconnect/failure cases, role/scope, native speech and known language/noise limitations. Verify budget monitoring and rehearse rollback. |
| P011.4 | Update public docs only with verified URLs and data claims. Capture an approved demo, check event submission requirements and publish only with authorization. |

## Proposed commands for approved later phases

These commands are a runbook, with new cloud configs and names to be implemented and reviewed before use. See the IAM plan for separate principals. Check billing/quotas and capture the pre-change state each time.

```powershell
$project = 'bhashakarya-hackathon'
$region = 'asia-south1'
$service = 'bhashakarya-api'
$site = 'bhashakarya-hackathon'
# P010.2 only after approval
gcloud services enable firestore.googleapis.com --project=$project
gcloud firestore databases list --project=$project
# Create only if absent and the location is approved.
gcloud firestore databases create --database='(default)' --location=$region --type=firestore-native --project=$project
firebase deploy --only firestore:rules,firestore:indexes --config firebase.cloud.json --project $project
# P010.7 only after approval
gcloud services enable iam.googleapis.com secretmanager.googleapis.com --project=$project
# P011.1 only after approval
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com --project=$project
gcloud artifacts repositories create bhashakarya --repository-format=docker --location=$region --project=$project
# Set $buildAccount to the separately approved custom build service-account resource name.
# Set $imageTag to the build's regional Artifact Registry image URI with a unique tag.
gcloud builds submit --config=infrastructure/cloudbuild.p010.yaml --ignore-file=infrastructure/cloud-build.gcloudignore --service-account=$buildAccount --substitutions="_IMAGE_URI=$imageTag" --region=$region --project=$project .
# Resolve $image to the built image's immutable digest URI. Start with IAM invocation enforced.
./scripts/deploy_cloud_run.ps1 -Image $image
# P011.2 from an isolated frontend build, with validated cloud VITE variables.
npm.cmd --prefix frontend run build -- --mode cloud
firebase hosting:channel:deploy demo-preview --only $site --expires 1d --config firebase.cloud.json --project $project
firebase hosting:clone "${site}:demo-preview" "${site}:live" --project $project
```

Public HTTP invocation needs organization-policy approval. The backend verifies Firebase ID tokens on protected routes regardless of Cloud Run invocation policy. Configure the Hosting site/target mapping explicitly in the future cloud config and set an exact preview origin before signing in. Build with an allowlisted source archive so local credentials, emulator data and logs never reach Cloud Build. [Cloud Run public access](https://docs.cloud.google.com/run/docs/authenticating/public) · [Hosting preview and clone](https://firebase.google.com/docs/hosting/test-preview-deploy)

The P011.1 deployment script fixes IAM-required invocation, the approved runtime identity, pinned environment secret, 0–2 instances, 1 vCPU, 512 MiB, concurrency 10, a 900-second request timeout and request-based billing. Verify `/health` and `/ready` through authenticated Cloud Run transport. Protected routes use a Firebase ID token in `Authorization` and the Cloud Run infrastructure token in `X-Serverless-Authorization`. A Cloud Run environment secret must be resolved before starting an instance. The private verification script never prints either token. [Cloud Run authenticated requests](https://docs.cloud.google.com/run/docs/authenticating/service-to-service) · [Pinned secrets on Cloud Run](https://docs.cloud.google.com/run/docs/configuring/services/secrets)

Before enabling native voice in a later approved revision, verify key project, usage and quota, require explicit `AGENT_PROVIDER=gemini_live` with `GEMINI_MODEL=gemini-4-live`, and keep the 180-second application cap below the 900-second Cloud Run timeout. The browser opens direct WSS only once the public gateway path is approved. Verify shared ticket replay defense, bounded usage and exact CORS/WSS origins before public invocation.

### P011.2 integration inputs

Use the verified Cloud Run service URL for HTTPS and its `wss://` equivalent at `/api/v1/ws/voice`. Build with `VITE_APP_MODE=cloud`, `VITE_BACKEND_URL` set to the verified API origin, `VITE_FIREBASE_PROJECT_ID=bhashakarya-hackathon`, `VITE_FIREBASE_AUTH_DOMAIN=bhashakarya-hackathon.firebaseapp.com`, `VITE_FIREBASE_APP_ID=1:13979720422:web:00eadf9767bbb4f442b927` and the registered web SDK API key. Keep the emulator variable unset. The Firebase SDK client key is separate from the backend Gemini credential. Use the `bhashakarya-hackathon` Hosting site, publish `frontend/dist` with a SPA fallback to `/index.html`, and allow exact live or approved preview origins. Ordinary browser Firebase ID tokens cannot invoke an IAM-private Cloud Run service. An approved public transport or a separately designed authenticated gateway is a prerequisite for end-to-end sign-in from Hosting.

### Rollback

Record previous revision traffic and Hosting release version before promoting. Restore a previously tested Cloud Run revision using `gcloud run services update-traffic bhashakarya-api --to-revisions=<previous-revision>=100 --region=asia-south1 --project=bhashakarya-hackathon`. Restore a previous Hosting release through Hosting release history, or deploy the previous immutable bundle using the same separate cloud config and project. For a first launch with no previous release, stop exposure by re-enabling the Cloud Run invoker check and revert Hosting to a safe static page after approval. Keep schema changes additive. Disable writes during triage if necessary. Roll back by releasing a prior app revision, never by deleting databases, disabling APIs globally or overwriting documents.

## P011.2 deployment record

The hosted mock release is live on `https://bhashakarya-hackathon.web.app` and its `firebaseapp.com` alias. Cloud Run `bhashakarya-api-00003-4q6` serves 100% traffic. `firebase.hosting.json` is the production-only Hosting config. Local emulators use `firebase.json`. First use `python scripts/build_cloud_frontend.py` to retrieve the existing Web SDK configuration, perform an isolated locked build and scan the bundle. Deploy only Hosting with `firebase deploy --only hosting --config firebase.hosting.json --project bhashakarya-hackathon --non-interactive`.

Run `python scripts/verify_cloud_run.py --project bhashakarya-hackathon --hardened` while private and use `--public` after the service-level invoker change. Use `--public --read-only` to recheck an existing deployment without creating Auth users, contexts or drafts. `--probe-writes` creates an isolated uncommitted draft and checks idempotency and stale confirmation. Use `python scripts/verify_hosted_browser.py` from the credential-authorized operator workspace against the live Hosting release. The browser entry point is Firebase Hosting. Cloud Run serves health at `/health`, and its root, OpenAPI and Swagger routes return `404 NOT_FOUND` in the public mock configuration. See the [P011.2 report](P011_2_IMPLEMENTATION_REPORT.md) for release identifiers and rollback.
