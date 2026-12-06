# P010.1 Google Cloud deployment readiness audit

**2026-12-05 · CONDITIONALLY READY FOR P010.2**

The project is active and linked to billing. Google Cloud CLI, Firebase CLI and Application Default Credentials can reach the requested project. The Firebase web app and Hosting site are registered. Firebase Auth has no initialized configuration and the Cloud Firestore API is disabled. The current application requires changes before it can use either managed service. The next approved step is to enable Cloud Firestore, inspect existing databases, initialize Firebase Auth and implement the cloud adapters and guarded seed. Hosting and Cloud Run deployment remain later phases.

## Verified project state

| Check | Result |
| --- | --- |
| CLI and project | Google Cloud CLI 594.0.1 through its installed SDK path. Firebase CLI 15.38.1. `gcloud` was missing from this terminal's PATH. No reinstall was needed. Both CLIs showed authenticated sessions. Active cloud project `bhashakarya-hackathon`, number `13979720422`, state `ACTIVE`. |
| Billing and ADC | `gcloud billing projects describe` returned billing enabled. ADC minted a token without disclosure, used quota project `bhashakarya-hackathon` and accessed project APIs. Direct billing read over ADC was disabled. The reported balance, expiry and budget settings remain unverified. |
| Firebase SDK | App ID `1:13979720422:web:00eadf9767bbb4f442b927`. The official SDK config returned `bhashakarya-hackathon.firebaseapp.com`, sender ID `13979720422` and a Firebase web API key. No key value was written to the audit. |
| Hosting | Site `bhashakarya-hackathon` is registered at [its default URL](https://bhashakarya-hackathon.web.app). The Releases API returned no release. There is no verified app deployment. |
| Firebase Auth | Published APIs are enabled. The Identity Platform configuration read returned `404 CONFIGURATION_NOT_FOUND`. An account inventory probe did not return a usable inventory. Existing application users cannot be assumed. |
| Cloud Firestore and other resource inventories | Firestore, Cloud Run, Cloud Build, Artifact Registry and Secret Manager calls returned `SERVICE_DISABLED`. A disabled API means inventory was not verified. The Storage list returned no bucket rows. The SDK's advertised bucket name is metadata. IAM listed one enabled Firebase Admin SDK service account. |
| IAM | Resource Manager `testIamPermissions` returned all 21 tested valid project-level permissions, including API enablement, Firestore database create/list, Firestore entities/index creation, Auth config/user access, service account creation and IAM policy, builds, registry, Cloud Run and Secret Manager permissions. This does not verify future runtime grants, resource-level Hosting version permission or constraints on public invocations. |
| Gemini key project | An existing local key was present. Owner lookup using official API Keys REST returned `SERVICE_DISABLED`. Its owning and billing project remain unknown. Do not assume the hackathon credits apply. Before P010.7 verify attribution in AI Studio or obtain narrowly approved lookup access. No external model inference ran during this audit. |
| Git and secrets | Handover branch `main` tracked `public/main` at `d3c0f5c`. The tree was clean before the audit. Gitleaks scanned the three published commits and root debug logs with no findings. The ignored local credential artifacts stay outside Git. No push was performed. |

Read-only commands exercised included `gcloud auth list`, `gcloud config get-value project`, `gcloud projects describe`, `gcloud billing projects describe`, `gcloud auth application-default print-access-token` with captured output, `gcloud services list --enabled`, resource list commands, Firebase project/app/site listing and Google REST calls for effective IAM, Auth, SDK config and Hosting releases. [Service matrix](GCP_SERVICE_MATRIX.md) · [API key ownership lookup](https://docs.cloud.google.com/api-keys/docs/reference/rest/v2/keys/lookupKey)

## What the implementation supports

| Capability | Evidence and cloud gap |
| --- | --- |
| Local backend and frontend | React uses a loopback-only validator and connects Auth Emulator unconditionally. FastAPI's configuration declares cloud selectors, but construction still calls `activate_local()`, including in Firestore and Firebase identity. The Firestore SDK uses anonymous emulator credentials. The server must honor Cloud Run's `PORT` and non-loopback bind. The Dockerfile currently copies the bundle but does not prove a deployable cloud image. |
| Grounding and inventory | Local repository and manifest-backed scoped retrieval provide source-version and excerpt citations. Deterministic stock evaluation, authorized alternative parts and maintenance-record tools are implemented and tested on synthetic fixtures. Cloud Storage, Agent Search and real CMMS connectors are absent. Keep bundled synthetic retrieval for the baseline. |
| Business actions and authorization | Work orders, reservations, transfers, procurement and supervisor decisions are implemented on local state with explicit confirmation, role/plant authorization, revision checks, idempotency, fresh inventory, committed receipts and audit events. The cloud transition needs cloud UID mapping, positive and negative Firebase auth tests and transaction regression on managed Firestore. |
| Voice and interruption | Native Gemini Live plus AudioWorklets, direct authenticated sockets, revision-aware barge-in and stale-action invalidation are implemented and exercised with synthetic audio. Current tickets are in process memory. They expire after 30 seconds and are single-use, with six per-process active voice slots. They require a shared atomic claim and lease to tolerate Cloud Run restarts/routing. |
| Demonstration | The verified sensor variant invalidated the C-07/SP-001 transfer, committed a fresh two-unit SP-006 C-08 reservation at WH-A-01 and linked the receipt in WOW. The observed 80 ms was a digital playback-stop command timing. English, Hindi and Hinglish exist in demo interaction options. Hindi/Hinglish interruption, physical microphones, controlled noise and transfer acknowledgement end-to-end still have verification gaps. |
| Cloud release status | P009 limits remain. The approved baseline is a controlled synthetic demo, with scope and evidence disclosed. Broader production readiness still requires cloud E2E, live provider stability and user acceptance. |

[Application architecture](ARCHITECTURE.md) · [API contract](API_CONTRACT.md) · [Security verification](SECURITY_VERIFICATION_REPORT.md) · [P009 evidence](FINAL_E2E_TEST_REPORT.md)

## Checks and acceptance of this audit

- Local Python regression ran with default offline flags. **52 passed, 35 skipped**, with one dependency deprecation warning. All **11 frontend tests passed**, and the frontend production build passed. The emulator, Edge and live provider suites were not rerun. The earlier verified baseline had 77 Python passes with emulator flags and seven standard Edge cases.
- Cloud verification proved project identity, billing linkage, authenticated Firebase metadata, current enabled API state and effective project access. It did not prove service provisioning, available project quotas under disabled APIs or application deployment.
- No cloud resource, API state, IAM grant, billing plan, environment configuration, GitHub repository or existing dataset was changed in P010.1.

## Required approvals and exact next step

Authorize **P010.2 for `bhashakarya-hackathon`**, including enabling only Cloud Firestore, selecting Mumbai **if** an approved database does not already exist, and initializing Firebase Authentication with email/password for invite-only synthetic users. Re-list databases after enablement before creating anything. Implement and test separate cloud adapters, a verified cloud UID mapping and a create-only seed with dry-run output. Confirm Firebase provider and named employee onboarding before operational writes. Obtain separate authorization for P010.7 IAM and secrets, P011 public transport, billable provisioning and any optional integration.

[Deployment plan, commands and rollback](GCP_DEPLOYMENT_PLAN.md) · [Service matrix](GCP_SERVICE_MATRIX.md) · [Cost assumptions](GCP_COST_CONTROL_PLAN.md) · [IAM plan](GCP_IAM_PLAN.md)
