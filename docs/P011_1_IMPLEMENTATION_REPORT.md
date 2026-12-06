# P011.1 private FastAPI deployment to Cloud Run

**2026-12-06 · CONDITIONALLY READY FOR P011.2**

P011.1 deployed the mock-first backend to a private Cloud Run service in Mumbai. Firebase Hosting and public invocation require separate approval. The Gemini secret is pinned and the app remains in mock mode while key ownership and effective billing are unresolved.

## Deployment and cloud evidence

| Item | Verified result |
| --- | --- |
| Project and billing | `bhashakarya-hackathon`, number `13979720422`. Existing CLI credentials and billing linkage worked. The owner reported upgraded credits. The amount, expiry, billing account type and applicability to the existing Gemini key were not independently verified. |
| APIs and resources | Enabled `run.googleapis.com`, `cloudbuild.googleapis.com` and `artifactregistry.googleapis.com`. Created Docker repository `bhashakarya` in `asia-south1`, Standard mode with a Google-managed encryption key, after finding no repository there. The regional Cloud Run listing had no previous service. |
| Build path | Cloud Build selects `13979720422-compute@developer.gserviceaccount.com`, which already has project-wide Editor. The local Docker Desktop build avoided that identity. Pushed to the approved Artifact Registry with the existing deployer using the gcloud credential helper. No Cloud Build job or new IAM grant ran. |
| Production image | Local Linux/AMD64 build succeeded under Docker Engine 29.8.1. The image ran as UID/GID `65534:65534` and imported FastAPI with networking disabled. Registry tag `p0111-7ceda21924b4c4be`, image index `sha256:e1b0449a235c47cdfdb338a0e1138a31c8507d90a70e0efdfff43255ae2f4657`. The serving Linux manifest is `sha256:f1c836de7acaa2682ec49513bbe53f0fa32403223e3126d761135689258182a2`. |
| Cloud Run | `bhashakarya-api` in `asia-south1`. Revision `bhashakarya-api-00001-l8z` is ready and serves 100% of traffic. [Private Cloud Run URL](https://bhashakarya-api-5nxaxf5zsa-el.a.run.app) · [Deterministic URL](https://bhashakarya-api-13979720422.asia-south1.run.app) |
| Runtime | `bhashakarya-backend@bhashakarya-hackathon.iam.gserviceaccount.com`. Request-based billing (CPU throttling enabled), 1 vCPU, 512 MiB, minimum 0, maximum 2 instances, concurrency 10, port 8080 and 900-second request timeout. |
| Invocation and secrets | IAM invoker check enforced. No `allUsers` or `allAuthenticatedUsers` service binding. The revision declares `GEMINI_API_KEY=bhashakarya-gemini-api-key:1` as a Secret Manager environment reference. Cloud Run resolves environment secrets before starting an instance. There is no secret-value endpoint. [Cloud Run secret behavior](https://docs.cloud.google.com/run/docs/configuring/services/secrets) |
| Configuration | Cloud env explicitly selects managed default Firestore, managed Firebase Auth, local synthetic knowledge and both mock provider settings. No emulator hosts or ADC credential file configured. Exact allowed origin `https://bhashakarya-hackathon.web.app`. |

## Private runtime smoke results

| Check | Observed result |
| --- | --- |
| Infrastructure and app authentication | Cloud Run denied an unauthenticated request. Authenticated `/health` and `/ready` returned HTTP 200 and minimal status objects. With Cloud Run authentication only, FastAPI rejected missing and invalid Firebase bearer tokens with 401. The script sent the two tokens in separate headers. |
| Runtime Firebase Auth and Firestore | All three existing demo users signed in and passed UID, role and plant checks through Cloud Run. The runtime verified Firebase tokens and user state, and read the corresponding employee records. Supervisor-only access succeeded for the supervisor and returned 403 for technician and administrator. The technician's cross-plant dashboard request returned 403. A separate valid unenrolled credential was not provisioned for this phase. The managed allowlist denial was exercised in P010.2 before employee seeding. |
| Managed data reads | Plant A dashboard, C-07 and C-08 details, maintenance history, warehouse stock, cited local knowledge, C-08 approved alternate SP-006, work-order list, transfer list and procurement request list all passed. The smoke script was corrected to use the actual `/procurement-requests` path after the initial read-only pass. |
| Runtime managed writes | One explicit smoke context and work-order draft passed. Replaying the same idempotency key returned the same draft. The C-07 → C-08 context change advanced the revision and invalidated the obsolete draft before any confirmation. Reading the context again recovered C-08. The test recorded only the isolated context, pending draft, idempotency state and audit events. It produced no receipt or committed business record and verified unchanged baseline stock. |
| Mock and WSS | The authenticated mock turn returned events and no implicit proposal. `/agent/config` showed `mock` and native voice disabled. Authenticated WSS upgrade was rejected with 403, and ticket creation returned `VOICE_UNAVAILABLE`. No real cloud audio or inference was invoked. |
| Runtime secret access | The revision was ready with Secret Manager version 1 wired as an environment variable. Successful authenticated requests exercised an instance that had already fetched that version during startup. No diagnostic published a value, hash or token. |

## Local verification and security

- The Cloud SDK allowlist and staging check selected **167** runtime files. The staged source contains the Docker ignore file, Dockerfile, dependency manifest, runtime Python sources and synthetic knowledge assets. It excluded key material, ADC files, Git, logs, emulator data and test artifacts. The local image size from Docker was 318,933,122 bytes before registry-layer deduplication.
- Fully redacted Gitleaks scans found no leaks in the build snapshot, pending files, or the three commits on the current branch. The actual authorized local Gemini key was also checked in memory against the uploaded source and pending files.
- Python regression against local in-memory and original emulator paths **92 passed, 10 opt-in skips**, with one dependency deprecation warning. Frontend **11 passed**, and Vite production build passed. Those checks did not invoke Gemini.
- Existing P010.2 inventory and Firebase Auth baseline, P010.7 secret ownership gap and public signup protection remain pertinent. No IAM or billing changes, GitHub pushes or Firebase Hosting deployment were made in P011.1.

## Gemini attribution and bounded activation

Official API Keys lookup returned `403 SERVICE_DISABLED` again, without displaying the key. P010.7 verified local Gemini setup and demo execution. The Cloud Run revision supplies the pinned cloud secret. Those results do not establish the key's owning project, billing account, quotas or hosted Gemini operation.

1. In [Google AI Studio API Keys](https://aistudio.google.com/api-keys), identify the existing local credential by its already-known key entry. Inspect its Project column and key restrictions privately. Record only the owning project and credential identifier. Do not share the key.
2. In [AI Studio Billing](https://aistudio.google.com/billing), select that exact project and check Free/Paid tier, linked billing, current usage and which credits apply. Then verify the model's project limits in [AI Studio Rate Limits](https://aistudio.google.com/rate-limit). The deployment project's credit upgrade alone cannot establish eligibility.
3. After separate approval, use an isolated **private** revision with `AGENT_PROVIDER=gemini_live`, `GEMINI_MODEL=gemini-4-live` and unchanged pin `GEMINI_API_KEY=bhashakarya-gemini-api-key:1`. Keep `AI_PROVIDER=mock` as the compatibility setting. Allow normal HTTPS/WSS egress to the Gemini Developer API, one verification session, 180 seconds maximum, synthetic audio and zero uncontrolled confirmations. Capture token usage only. Retain the mock revision for traffic rollback.
4. The published paid rate for Gemini 4 Live is $3 input and $12 output per million audio tokens. Three minutes each of input and output audio is approximately $0.069 before text, retries, additional context and taxes using the published rounded audio minute rates. Actual payer and eligible quota remain unknown. [Gemini 4 Live pricing](https://aistudio.google.com/docs/pricing#gemini-4-live)

## WebSocket and P011.2 prerequisites

Cloud Run accepts WebSockets, which remain subject to the service timeout. The current backend caps native sessions at 180 seconds and Firebase token expiry, with separate connect/idle and turn limits and bounded PCM buffers. Auth scopes, conversation context, revision numbers, pending drafts, idempotency, stock and audit persist in Firestore. Playback queue, socket state, voice ticket grants and active-user admission are process-local. Two instances or restart can route a reconnect away from the issuing process. HTTP context recovery reads the authoritative revision. It cannot revive an obsolete action. Persist one-time ticket claims and session leases in a shared store before public voice. Native audio, reconnect on different instances and barge-in were not claimed as cloud mock successes. [Cloud Run WebSockets](https://docs.cloud.google.com/run/docs/triggering/websockets) · [Voice protocol](VOICE_STREAMING_PROTOCOL.md)

For P011.2, use the canonical HTTPS URL above for the production API and `wss://bhashakarya-api-5nxaxf5zsa-el.a.run.app/api/v1/ws/voice` once voice is approved. Use site `bhashakarya-hackathon`, the registered web app with ID `1:13979720422:web:00eadf9767bbb4f442b927`, public Firebase SDK settings and a SPA rewrite to `/index.html`. A browser Firebase token authenticates to FastAPI and cannot by itself invoke an IAM-private Cloud Run service. Separate approval is required for public transport with the existing application authorization, or for a separately designed authenticated gateway. Do not expose the key or relax role and plant checks. [Frontend deployment inputs](GCP_DEPLOYMENT_PLAN.md#p0112-integration-inputs)

## Cost and rollback

One registry repository and one scale-to-zero Run service were provisioned. No dedicated compute, connector, staging bucket, Cloud Build execution or new datastore was needed. Request-based scaling limits this demo to two instances and keeps idle minimum at zero. No measured invoice amount is available. Storage on retained image layers, request execution, logs and egress can be charged. The ₹5,000 budget remains alert-only. Local Docker avoided Cloud Build consumption. [Cost plan](GCP_COST_CONTROL_PLAN.md)

The first known-good rollback target is `bhashakarya-api-00001-l8z`. No earlier revision exists. After a later deployment, restore this mock revision using the following approved rollback procedure.

```powershell
gcloud run services update-traffic bhashakarya-api --to-revisions=bhashakarya-api-00001-l8z=100 --region=asia-south1 --project=bhashakarya-hackathon
# If the original revision is unavailable, create a private mock revision from the approved image.
./scripts/deploy_cloud_run.ps1 -Image 'asia-south1-docker.pkg.dev/bhashakarya-hackathon/bhashakarya/bhashakarya-api@sha256:e1b0449a235c47cdfdb338a0e1138a31c8507d90a70e0efdfff43255ae2f4657'
# After any future public approval, restore private invocation when required:
gcloud run services update bhashakarya-api --invoker-iam-check --min=0 --max=1 --region=asia-south1 --project=bhashakarya-hackathon
# Remove only any later public invoker binding, after verifying it exists.
gcloud run services remove-iam-policy-binding bhashakarya-api --member=allUsers --role=roles/run.invoker --region=asia-south1 --project=bhashakarya-hackathon
```

Retain the matched image and secret references. With approval, use internal ingress and zero minimum to stop external consumption if needed. For a separately approved cleanup, confirm that the Mumbai service has no consumers, identify the exact image digest and check other revisions and workloads for references. Delete only the named Run service and any explicitly approved unused image. Delete the new repository only if it is empty, unshared and approved. Leave managed Firestore, Firebase Auth accounts, shared keys and fixtures intact.

## Changed files and sanitized commands

- `backend/Dockerfile`, `.dockerignore` and `infrastructure/cloud-build.gcloudignore` define the secure runtime build context.
- `scripts/deploy_cloud_run.ps1` and `scripts/verify_cloud_run.py` prepare repeatable pinned deployment and two-layer private verification.
- This report, deployment plan, service matrix, IAM and cost plans, progress tracker and the complete original prompt were updated locally.

```powershell
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com --project=bhashakarya-hackathon
gcloud artifacts repositories list --location=asia-south1 --project=bhashakarya-hackathon
gcloud artifacts repositories create bhashakarya --repository-format=docker --location=asia-south1 --project=bhashakarya-hackathon
# Docker built from the 167-file reviewed snapshot for linux/amd64 and pushed to the regional registry.
# The gcloud credential helper was scoped to an ignored temporary Docker config.
./scripts/deploy_cloud_run.ps1 -Image 'asia-south1-docker.pkg.dev/bhashakarya-hackathon/bhashakarya/bhashakarya-api@sha256:e1b0449a235c47cdfdb338a0e1138a31c8507d90a70e0efdfff43255ae2f4657'
python scripts/verify_cloud_run.py --project bhashakarya-hackathon --probe-writes
```

The deployment and verification scripts used the actual installed gcloud SDK path when the terminal PATH did not include it.
