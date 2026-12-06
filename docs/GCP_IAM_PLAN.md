# GCP IAM and secret plan

Scope `bhashakarya-hackathon` only. The P010.7 runtime identity and its direct bindings are recorded below. Do not use the default build or Firebase Admin SDK identities for the application.

P010.2 used the already-authorized workstation ADC for the Firebase Admin SDK and Firestore seed. No IAM bindings were changed. The future runtime identity still needs separately approved permissions. It must be capable of reading account state for Firebase token revocation checks as well as accessing the scoped Firestore data.

| Principal | Proposed access |
| --- | --- |
| Owner or delegated provisioner | Time-bound API enablement and Firestore location/database creation. Auth provider initialization, Firebase Rules/Hosting setup, billing and IAM changes require owner approval. Keep project Owner/Editor off deployment and runtime identities. |
| Cloud seed operator/job | Dedicated identity with `roles/datastore.user` or narrower custom create/read permissions and tightly scoped Auth user admin capability during enrollment. Use an idempotent create-only runner with a target lock. Remove provisioning privileges once the demo fixtures and employees are verified. |
| Runtime `bhashakarya-backend@bhashakarya-hackathon.iam.gserviceaccount.com` | `roles/datastore.user` with a condition limited to the Native `(default)` database. The custom project role `bhashaFirebaseUserLookup` contains only `firebaseauth.users.get` for Firebase revocation, user state and readiness. `roles/secretmanager.secretAccessor` is bound directly on `bhashakarya-gemini-api-key` only. |
| Explicit build service account | Push images with `roles/artifactregistry.writer` on the designated repository, write build logs and read the selected staging objects. Constrain Cloud Build source staging and omit credentials. Source deploy's `roles/run.builder` is a separate optional workflow. |
| Deployer and Hosting release identity | The existing ADC principal passed `iam.serviceAccounts.actAs` for the runtime account. This phase did not grant a new attach role or Token Creator. If a separate P011.1 deployer needs attach access, grant it on that exact service account only after approval. Hosting and build identities are separate. |

P011.1 found that Cloud Build's default Compute Engine account has an existing project-wide Editor binding. The local Docker build path uses the existing deployer only for the regional image upload and avoids this build account. A later dedicated Cloud Build account would require separate approval for narrow staging-object reads, registry writes and build logging. [Cloud Build identity guidance](https://docs.cloud.google.com/build/docs/securing-builds/configure-user-specified-service-accounts)

P011.1 verified the attached service account on ready revision `bhashakarya-api-00001-l8z`. Authenticated readiness and protected application checks exercised Firestore and Firebase Auth. Cloud Run resolved the pinned Secret Manager reference at instance startup. No new invoker binding was needed. The existing deployer used infrastructure authentication, and the service continues to require Firebase authentication on protected routes. [P011.1 results](P011_1_IMPLEMENTATION_REPORT.md)
| Optional Storage / search / Vertex | Grant read-only object access on the approved private bucket and exact search/data access only after those optional phases. No cross-project or broad role grants. |

[Cloud Run deployment roles](https://docs.cloud.google.com/run/docs/reference/iam/roles) · [Firestore IAM](https://cloud.google.com/firestore/docs/security/iam) · [Identity Platform IAM](https://cloud.google.com/identity-platform/docs/access-control) · [Secret Manager access](https://cloud.google.com/secret-manager/docs/access-control)

## Security acceptance before public invocations

1. Verify account, project, effective deployer and resource-scoped runtime permissions. Inspect org restrictions for public Cloud Run invocation. A public transport endpoint still requires verified Firebase ID tokens for protected operations. Limit unauthenticated surface to sanitized health/readiness, and decide explicitly whether to expose Swagger.
2. Configure runtime auth via attached ADC. Do not download service account JSON. Keep GCP/Firebase admin creds and Gemini keys out of client, environment templates, build contexts and logs. The Firebase web SDK key is public client configuration. Check its restrictions independently.
3. Verify Gemini key ownership, status, project billing and model quotas through approved tooling. Store the secret via approved secure input, pin a numeric version, test recovery and keep the previous known-good version until rollback checks pass. Never put the key in CLI arguments or GitHub.
4. Verify deny-all Firestore client rules. Admin SDK uses IAM, so maintain runtime role and plant checks, transactional revision and stock validation, idempotency and audit independently. Exercise wrong-project, disabled, revoked and expired tokens. Verify the runtime cannot modify IAM, grant roles, manage Auth accounts or read other secrets.
5. Restrict CORS and WebSocket origins to exact approved HTTPS values. Use ticket digests, short TTL, one-time transactions and bounded leases. Reject replay or mismatched origin and context. Rate-limit and emit sanitized operational events. [Existing app security](SECURITY_MODEL.md)

### Verify and roll back P010.7 bindings

```powershell
$project = 'bhashakarya-hackathon'
$runtime = "bhashakarya-backend@$project.iam.gserviceaccount.com"
gcloud projects get-iam-policy $project
gcloud iam service-accounts keys list --iam-account=$runtime --managed-by=user --project=$project
gcloud secrets get-iam-policy bhashakarya-gemini-api-key --project=$project
gcloud secrets versions describe 1 --secret=bhashakarya-gemini-api-key --project=$project
```

The Firestore condition is `resource.name == "projects/bhashakarya-hackathon/databases/(default)"` with title `bhashakarya-default-database`. The data role includes document-level deletion within this database, so enforce all business access in FastAPI and keep credentials confined to the dedicated runtime. It provides no database/index administration. The runtime writes to stdout/stderr and has no added Logging writer role. [Firestore per-database conditions](https://docs.cloud.google.com/datastore/docs/manage-databases#configure_per-database_access_permissions)

For rollback, stop routing to the affected revision first if deployed. Remove only this runtime member's secret binding, its custom Auth project binding and the existing Firestore binding using the exact condition. Keep the secret version for review, or disable it after approval. Deleting keys, the service account, secret or database is unnecessary for rollback. If a key was exposed, request approval to rotate it in its owner project before production use.

## P011.2 public invocation

The service-level Cloud Run setting `run.googleapis.com/invoker-iam-disabled=true` allows the public Firebase Hosting browser to reach the existing API. The service policy has no `allUsers` or `allAuthenticatedUsers` grants. Firebase ID-token verification, revocation checks, active employee enrollment, role enforcement and plant scope protect business data. The backend's dedicated identity remains the only application path to managed Firestore. Disable public invocation with `--invoker-iam-check` on `bhashakarya-api` before restoring the P011.1 revision. See the [P011.2 report](P011_2_IMPLEMENTATION_REPORT.md).
