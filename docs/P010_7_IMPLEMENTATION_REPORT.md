# P010.7 Secret Manager, runtime identity and IAM

**2026-12-05 · CONDITIONALLY READY FOR P011.1**

The runtime identity, least-privilege bindings and pinned Secret Manager version are prepared for `bhashakarya-hackathon`. Launch requires separate P011.1 approval. Actual Cloud Run identity access, effective organization policy for public invocation and Gemini billing-project attribution remain unverified.

## Verified cloud state and changes

| Check | Result |
| --- | --- |
| Target and baseline | Verified the active project number `13979720422`, authenticated CLI, existing billing linkage and ADC token mint. The existing CLI principal has an Owner binding. The backend runtime account and its bindings were absent. One pre-existing Firebase Admin SDK service account was present and left untouched. |
| APIs | Enabled `iam.googleapis.com` and `secretmanager.googleapis.com` and confirmed both active. Firestore and Identity Toolkit remained enabled. Cloud Run, Cloud Build, Artifact Registry, Vertex AI and Discovery Engine were outside this rollout. |
| Existing database | Reverified the Standard Native database in Mumbai, deletion protection enabled, and 10 ready composite indexes. The phase did not reseed the 958 fixtures. |
| Runtime identity | Created `bhashakarya-backend@bhashakarya-hackathon.iam.gserviceaccount.com` and verified its project and email. CLI returned an empty user-managed key list and no direct account IAM bindings. No key file, direct user impersonation grant or project-level Token Creator grant was created. |
| Firestore policy | `roles/datastore.user` for this runtime principal with title `bhashakarya-default-database` and exact condition `resource.name == "projects/bhashakarya-hackathon/databases/(default)"`. Supports reads, writes and transactions in the approved default database. Document deletion is included in the data role and application authorization still applies. Database and index administration are outside the role. |
| Firebase Auth policy | The project-level custom role `projects/bhashakarya-hackathon/roles/bhashaFirebaseUserLookup` has exactly `firebaseauth.users.get`. Firebase Admin uses this for account lookup, revocation, disabled-state checks and readiness. There are no capabilities to create accounts, modify settings, or set custom claims in this role. |
| Secret scope | `roles/secretmanager.secretAccessor` appears as the only direct Secret Manager binding on `bhashakarya-gemini-api-key`. Its only direct member is the intended runtime identity. No project-wide secret or logging role was added to the runtime. |
| Deployer attach | The active ADC principal's service-account `testIamPermissions` returned `iam.serviceAccounts.actAs` and did not return token-mint permission. No additional attach or impersonation grant was needed or performed. |
| Effective policy and runtime | Project IAM and direct secret IAM readback matched the intended bindings. The Policy Troubleshooter API reported `SERVICE_DISABLED`. Effective organization policy queries did not return rules for service account keys, allowed domains, resource locations or public Cloud Run invocation. No API enablement or temporary compute was used to close this verification gap. Test the attached identity on the private P011.1 revision. |

[Firestore conditional access](https://docs.cloud.google.com/datastore/docs/manage-databases#configure_per-database_access_permissions) · [Firebase permissions](https://docs.cloud.google.com/identity-platform/docs/access-control) · [IAM plan and rollback](GCP_IAM_PLAN.md)

## Secret handling and provider

| Item | Result |
| --- | --- |
| Resource and version | `projects/bhashakarya-hackathon/secrets/bhashakarya-gemini-api-key/versions/1`, `ENABLED`, automatic replication. No scheduled rotation. |
| Value transfer and readback | Read the existing ignored local `.env` in memory and uploaded over the official Secret Manager HTTPS API using ADC. Verified operator readback against the local key in memory with a constant-time compare. No key was recorded in arguments, history, application logs or plaintext temporary files. The local source was preserved. This is operator access verification. Runtime identity access remains pending. |
| SDK and model | Backend uses `GEMINI_API_KEY` through `SecretStr` and `google.genai.Client(..., vertexai=False)`. Effective model `gemini-4-live`. The Developer API metadata returned HTTP 200 and Live accepted a setup with no inference payload. |
| Key project and billing | Official API Keys owner lookup returned 403 `SERVICE_DISABLED`. No unrelated API was enabled to resolve it. The nominal owner project, its billing association and credit eligibility are unverified. The existing authorized key was stored without rotating or replacing it. The first deployment template defaults to mock AI pending owner/billing confirmation. |
| Production mapping | Pin `GEMINI_API_KEY=bhashakarya-gemini-api-key:1`. Cloud Gemini Live requires a process-injected secret and rejects key material in configuration files. Cloud Run mode rejects developer credential/config file environment overrides. The future platform supplies attached ADC for Firebase Auth and Firestore. |

## Firebase signup and auth regression

- Confirmed Identity Platform email/password configuration, including the existing `disabledUserSignup=true` flag.
- Used a fresh random synthetic address and confirmed it had no identity before testing. The public client signup call returned **HTTP 400 `ADMIN_ONLY_OPERATION`**. The post-check found no account, so cleanup was unnecessary.
- Technician, Supervisor and Administrator signed in afterward. Managed FastAPI verified UID mappings, Firebase tokens, roles and plant scope. The earlier unlisted-user denial is documented in P010.2. Wrong password, direct Firestore client read/write denial, C-07/C-08 and baseline stock checks also passed. No managed business transaction ran. [P010.2 access boundary verification](P010_2_IMPLEMENTATION_REPORT.md)

## Code, regression and build inputs

- Backend `backend/app/config.py` and `.env.cloud.example` implement separate cloud and local secret loading and fail closed on mixed credentials. `tests/test_cloud_config.py` exercises missing, file-based and injected cloud credentials and serialization safeguards.
- `scripts/verify_cloud.py` adds the authorized fresh-address check and cleanup guard.
- `infrastructure/cloud-run.env.yaml`, `infrastructure/cloudbuild.p010.yaml` and `infrastructure/cloud-build.gcloudignore` are prepared deployment inputs. The installed SDK's upload filter selected exactly **166** expected source and synthetic knowledge files. Credentials, emulator exports and logs are outside the context. No cloud build or deploy ran.
- Local backend regression ran against the original emulators. **92 Python tests passed**, 10 opt-in cases skipped, and one dependency deprecation warning was recorded. Frontend **11 passed**, and the production build passed.
- Local Edge used an isolated emulator database and synthetic audio. The focused Gemini Live test passed in 1.5 minutes. It invalidated the C-07/SP-001 proposal, accepted C-08, created the freshly confirmed SP-006 receipt and displayed the WOW timeline. The browser measured 80 ms from qualifying input to playback stop command. Physical-device, fresh Hindi/Hinglish barge-in and controlled-noise reliability remain outside this run.
- Prompt archive, readiness report, service matrix, deployment, IAM, cost and progress docs were updated locally.
- Fully redacted Gitleaks scans found no leaks in the three commits on `main` or in the pending files. A direct in-memory comparison found no copy of the configured local credential in pending files.

## Sanitized execution record

```powershell
gcloud services enable secretmanager.googleapis.com iam.googleapis.com --project=bhashakarya-hackathon
gcloud iam service-accounts create bhashakarya-backend --display-name="BhashaKarya Backend Runtime" --project=bhashakarya-hackathon
gcloud iam service-accounts keys list --iam-account=bhashakarya-backend@bhashakarya-hackathon.iam.gserviceaccount.com --managed-by=user --project=bhashakarya-hackathon
gcloud iam roles create bhashaFirebaseUserLookup --title="BhashaKarya Firebase User Lookup" --permissions=firebaseauth.users.get --stage=GA --project=bhashakarya-hackathon
# Applied the two reviewed project IAM bindings using gcloud and verified their readback.
gcloud projects get-iam-policy bhashakarya-hackathon
# Created and verified the secret through Secret Manager REST using ADC; payload withheld.
# Read the version metadata through the API and saw version 1 in ENABLED state.
python scripts/verify_cloud.py --project bhashakarya-hackathon --stage signup
python -m pytest -q
npm --prefix frontend test
npm --prefix frontend run build
```

The live Playwright run selected the existing `real barge-in corrects` test using `BK_BARGE_LIVE=1` and `BK_BARGE_SENSOR=1`. Logs and captures are ignored.

## Cost, rollback and P011.1 handover

One secret/version and a few administrative/one-time readback requests are the new metered surface. No charge was independently measured. Free allowances are account-wide and monthly. The ₹5,000 budget is alert-only. [Cost breakdown](GCP_COST_CONTROL_PLAN.md)

Rollback entry points are the exact secret-accessor member, the narrow Auth role binding and the exact Firestore condition. Disable the affected secret version only with approval if needed; preserve audit evidence and the Firebase database. Do not remove unrelated IAM, destroy versions or change existing service agents. [IAM rollback](GCP_IAM_PLAN.md)

After separate P011.1 approval, check deployment and build identity permissions, enable only its authorized APIs, build an immutable image and deploy **private** `bhashakarya-api` in `asia-south1`. Use `bhashakarya-backend`, the pinned secret reference and the provided mock-first env template. Verify `/health`, `/ready`, attached-identity Firestore/Auth/secret access and rollback. Authorize public invocation separately. Enable paid or public native Gemini traffic only after attribution, quotas and WebSocket ticket safety are verified. [Deployment commands](GCP_DEPLOYMENT_PLAN.md)
