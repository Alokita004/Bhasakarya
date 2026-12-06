# P011.2 — Firebase Hosting and secure public application integration

Executed on December 6, 2026 in `bhashakarya-hackathon` (`13979720422`).

**CONDITIONALLY READY FOR BASELINE CLOUD E2E.** The authenticated mock workflow is deployed and verified. Positive native audio and hosted voice reconnection remain pending Gemini attribution, separate approval, and verification of shared voice session state.

## Deployment

| Item | Verified configuration |
| --- | --- |
| Firebase Hosting | `https://bhashakarya-hackathon.web.app`, using the existing default site and registered Web app `1:13979720422:web:00eadf9767bbb4f442b927` |
| Hosting release | `sites/bhashakarya-hackathon/releases/1796522711873000`, version `79d588ab9b329313`, deployed at 07:35:11 IST. Earlier rollback version `0f05123260ff3e05` has the original CSP, which blocked inlined fonts. |
| Backend | `https://bhashakarya-api-5nxaxf5zsa-el.a.run.app`, Cloud Run `bhashakarya-api` in Mumbai (`asia-south1`) |
| Cloud Run revision | `bhashakarya-api-00003-4q6`, 100% traffic, Artifact Registry digest `sha256:261be0a33a50619e5d32e29fd4ccbfccb109e576ba4088fbc94159cbd53b2652` |
| Invocation | Service-level `--no-invoker-iam-check` with `run.googleapis.com/invoker-iam-disabled=true` and no public principals in the service IAM bindings. Firebase employee authorization applies to protected requests. |
| Runtime | `bhashakarya-backend@bhashakarya-hackathon.iam.gserviceaccount.com`, `bhashakarya-gemini-api-key:1`, managed Firestore `(default)`, managed Firebase Authentication, and `APP_PUBLIC_MOCK=true` with explicit `AGENT_PROVIDER=mock` |
| Capacity | 0–2 instances, 1 vCPU, 512 MiB, concurrency 10 per instance, request-based billing and 900-second request timeout |

## Security preflight and public checks

- The private candidate passed the route dependency audit and explicit checks for missing/invalid Firebase tokens, valid unenrolled identities, and disabled identities. All three seeded employee roles signed in. Technician cross-plant access and technician/administrator approval-queue access returned HTTP 403. Scoped supervisor access succeeded. After enabling invocation, the public smoke repeated the employee, role and plant checks successfully. Isolated Auth-only probes were disabled after use and have no employee profiles.
- Fresh-address signup returned HTTP 400 `ADMIN_ONLY_OPERATION`. The attempted identity did not persist. Authenticated browser-equivalent direct Firestore read and preconditioned write returned HTTP 403.
- Public liveness returned only `{"status":"ok"}`. Readiness required a verified employee. Docs, Redoc and OpenAPI returned HTTP 404. A 65,537-byte POST returned HTTP 413. Both exact Hosting origins passed CORS. An unapproved origin received no permission.
- Public mock requests have a five-second mutation body read limit and a five-second Firebase Admin HTTP timeout. The guard applies 600 attempted requests per minute per instance and 120 requests per authenticated UID, of which at most 24 are mutations. HTTP 429 includes `Retry-After` and the standard API error envelope. These are in-memory application limits. They allow Cloud Run invocation and network costs before rejection and take effect independently on each instance.
- WSS `/api/v1/ws/voice` rejected upgrades with the approved and unapproved origins. An authenticated ticket request reported `VOICE_UNAVAILABLE`. No Gemini session or protected socket operation was started. The protocol separately validates the exact browser origin and consumes an origin-bound single-use ticket before sending protected data when voice is enabled. The current voice implementation has a five-second handshake, 45-second receive idle limit, 180-second connection ceiling bounded by token expiry, and bounded audio frames. Positive production audio, reconnect, expiration and multi-instance voice behavior require a separately approved live phase. Tickets and active voice connections currently use in-process state while managed Firestore persists business context, confirmations and idempotency. Shared ticket state requires verification before live use across multiple instances.

## Workflow evidence

- The runtime returned managed equipment C-07 and C-08, C-07 maintenance, scoped inventory and the approved C-08 part alternative. Grounded knowledge returned citations. Work orders, transfers and procurement reads succeeded.
- The private candidate handled a mock text turn, persisted an isolated proposed work order, replayed the same idempotency key to the same draft, and invalidated that draft after C-07 was corrected to C-08. Stale confirmation returned HTTP 409 and a fresh request recovered C-08. The check compared the same SP-006 warehouse inventory before and after. No work order or stock change was committed. The isolated contexts and draft state were retained. The technician read the persisted action invalidation audit event from the final public revision. The mock path cannot supply the timed native-audio evidence required for a new WOW card highlight.
- Eleven frontend tests passed. The cloud production build used the npm lockfile and Firebase SDK configuration from the official CLI. Gitleaks scanned all 14 production files after substituting the exact registered public Firebase browser key in a temporary scan copy. The build also checked for the configured Cloud Run URI, voice route, project and app IDs and excluded local service endpoints, the existing secret and demo passwords.

## Production browser evidence

Three Microsoft Edge tests passed on the hosted release against the final Cloud Run revision. They exercised HTTPS deep linking, invalid Firebase login, all three demo roles, authenticated dashboard and inventory, session persistence across refresh, C-07 maintenance, microphone preview with Edge's fake audio device and a mock knowledge response with a source drawer. Supervisor navigation opened the approval queue. Technician and administrator navigation respected the approval role boundary. Signing out prevented access to protected routes. The finalized Hosting CSP permits the two existing inlined WOFF2 fonts and kept external script and connection origins scoped. Edge reported no tested security-policy, CORS, fetch or page errors and no loopback requests. Both Firebase domains served no-cache HTML and immutable hashed assets. The Overview WOW card rendered its current state.

## Follow-up on `NOT_FOUND`

Live resource metadata matched the recorded Hosting release and Cloud Run revision, with 100% traffic on the recorded revision. No partial deployment was found. The existing deployment was checked without redeploying, creating users, or recording business mutations.

| URL or path | Live response |
| --- | --- |
| [Firebase Hosting app](https://bhashakarya-hackathon.web.app) and `/login`, `/inventory`, `/live`, `/procurement` | HTTP 200 SPA HTML. Protected pages require employee sign-in. |
| [Cloud Run health](https://bhashakarya-api-5nxaxf5zsa-el.a.run.app/health) and `/health/live` | HTTP 200 with minimal status. |
| Cloud Run `/ready`, `/health/ready`, `/api/v1/auth/me` | HTTP 401 without a Firebase token. Verified employee requests to readiness and profile succeeded. |
| Cloud Run `/`, `/docs`, `/redoc`, `/openapi.json` | HTTP 404 `NOT_FOUND`. The API root is unregistered and documentation routes are disabled in the public mock configuration. |
| Cloud Run `/api/v1/procurement` and `/api/v1/procurement-requests` | The first path returns HTTP 404. The supported procurement route returned HTTP 200 for the enrolled technician. |

Cloud Run logs contained 404s for the API root, documentation paths and `/api/v1/procurement`. The original failing URL was unavailable, so the exact request could not be attributed. `python scripts/verify_cloud_run.py --project bhashakarya-hackathon --public --read-only` passed the route, role, plant, CORS, mock and WSS denial checks. The targeted `python scripts/verify_hosted_browser.py --grep procurement` check passed in Edge. A logged-out browser opened the procurement deep link, signed in as the technician, returned to that page, and loaded managed requisitions from `/api/v1/procurement-requests`.

## Regression and credential scans

| Command or check | Result |
| --- | --- |
| `python -m pytest -q tests backend/tests` with Firebase integration and backend emulator flags | 98 passed, 10 skipped with real Gemini opt-ins disabled, one existing Starlette dependency warning. Includes the local Firestore concurrent reservation and context correction regression. |
| `npm test` in the isolated production-build workspace | 11 passed |
| `npm --prefix frontend run typecheck` in the local workspace | Passed |
| `python scripts/build_cloud_frontend.py` | Production build and credential exclusion checks passed. Gitleaks found no leaks in 14 production assets. |
| Gitleaks on pending source changes and `git diff --check` | Passed. Matched the original attached prompt at the end of `Prompt.md` and verified changed documentation links. |
| `python scripts/verify_cloud.py --project bhashakarya-hackathon --stage signup` | Fresh signup denied, three roles verified and direct Firestore access denied. |
| `python scripts/verify_cloud_run.py --project bhashakarya-hackathon --hardened` followed by `--public` | Passed on the final revision. The earlier private candidate also passed `--probe-writes` with unchanged stock. |
| `python scripts/verify_hosted_browser.py` | 3 hosted Edge tests passed. |

## Cost and Gemini activation boundary

The subsequent P011.2.1 review records the owner's AI Studio verification, the in-memory key match, the published Free tier limits, and the local shared-admission verification. [P011.2.1 verification](P011_2_1_VOICE_VERIFICATION.md)

The intended monthly budget remains ₹5,000. Public requests can consume Cloud Run CPU, network, Firebase Auth and Firestore reads. Monitor Cloud Run requests, instances, 4xx/5xx, Firestore reads and the billing dashboard during demo traffic. Budget alerts provide notification. Dedicated gateway, load balancer, VPC connector and extra compute were outside this phase.

The authorized Gemini ownership lookup returned HTTP 403 `SERVICE_DISABLED`. The key's owner, pricing tier, billing account, credit eligibility, model availability and quotas are unverified. To resolve attribution, privately select the existing key in AI Studio API Keys and record its Project entry. Select the same project in AI Studio Billing to verify tier, linked account and credit eligibility, then check that project's model access and quotas in Rate Limits. [API Keys](https://aistudio.google.com/api-keys) · [Billing](https://aistudio.google.com/billing) · [Rate Limits](https://aistudio.google.com/rate-limit)

Separate approval is required for paid `AGENT_PROVIDER=gemini_live` with the verified `GEMINI_MODEL` and existing `bhashakarya-gemini-api-key:1`. `gemini-4-live` is the candidate from the existing integration. Confirm its availability and price for the attributed project first. For an initial test, use one operator, one concurrent session on one instance and one session of up to 180 seconds. At published paid rates of approximately $0.005 per input audio minute and $0.018 per output audio minute, three minutes budgeted in each direction estimates $0.069 before text, tools or retries. Keep test volume and retries within the approved spend and check usage immediately. Restore the tested mock revision and limits after the test. [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing) · [Live API](https://ai.google.dev/gemini-api/docs/live)

## Rollback

```powershell
gcloud run services update bhashakarya-api --invoker-iam-check --region=asia-south1 --project=bhashakarya-hackathon --quiet
gcloud run services update-traffic bhashakarya-api --to-revisions=bhashakarya-api-00001-l8z=100 --region=asia-south1 --project=bhashakarya-hackathon --quiet
gcloud run services describe bhashakarya-api --region=asia-south1 --project=bhashakarya-hackathon
```

Restore private invocation before switching to P011.1. The private candidate smoke verified the protected ingress behavior before public activation. After rollback, anonymous liveness must return HTTP 401 or 403, the intended revision must have 100% traffic, and the private smoke must still show the mock provider. The known-good P011.1 revision remains the backend rollback target.

Firebase Hosting can restore version `0f05123260ff3e05` from the Hosting release history. That version has the earlier font policy. Use `firebase hosting:disable --site bhashakarya-hackathon --project bhashakarya-hackathon` if the site must be taken offline, or publish an approved maintenance-only release. Verify the public responses on both Hosting domains afterward. Restore `infrastructure/cloud-run.env.yaml` and `firebase.hosting.json` from the intended revision before rebuilding. No destructive rollback was performed. [Firebase Hosting release management](https://firebase.google.com/docs/hosting/manage-hosting-resources)
