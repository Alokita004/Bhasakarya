# P011.2.2 controlled Gemini Live cloud activation

Executed on December 6, 2026 in `bhashakarya-hackathon`, Mumbai (`asia-south1`).

**GEMINI LIVE ACTIVATION BLOCKED.** Real hosted audio was verified, but the end-to-end correction did not pass before the controlled allowance was exhausted. The public app is on the stable mock revision.

## Deployment evidence

| Stage | Cloud Run or Hosting release | Evidence |
| --- | --- | --- |
| P011.2 starting state | `bhashakarya-api-00003-4q6`, Hosting release `1796522711873000` | Existing mock deployment, managed Firebase Auth and Firestore, service-level public invocation and no public IAM principal binding. |
| Stage A mock | `bhashakarya-api-00006-naw`, image `sha256:5422a13294087cd690f854c59f20e5af5de0e5060226b6c0d9ee69d92fd17319` | Passed zero-traffic smoke before promotion. Retained as the immediate rollback target. |
| Managed admission | `bhashakarya-api-00008-saf` | Zero-traffic mock revision passed cloud lease, authentication and stale-state tests. |
| Bounded live candidate | `bhashakarya-api-00009-ceb`, image `sha256:2871eef1a21fbb017a64e85ccaf43b109ecd9f2320ff30731f648bc7ff27e9ea` | Accepts only the existing synthetic technician for native voice, with a persisted five-attempt cap and no text or acknowledgement Gemini path. |
| Browser compatibility release | `1796525441941000`, version `39c19c347240d8cd` | Vite cloud bundle passes Firebase ID token in the first WSS frame and keeps tokens out of URLs. The bundle passed a redacted scan across 14 production assets. |

The hosted app is at [Firebase Hosting](https://bhashakarya-hackathon.web.app). The [public backend health endpoint](https://bhashakarya-api-5nxaxf5zsa-el.a.run.app/health) returns minimal status. The service uses the existing keyless `bhashakarya-backend@bhashakarya-hackathon.iam.gserviceaccount.com` identity, pinned `bhashakarya-gemini-api-key:1`, managed Firestore and Firebase Auth. Capacity stays at 0–2 instances, 1 CPU, 512 MiB, concurrency 10, and request-based billing.

## Configuration and verified bounds

Stage A used `APP_PUBLIC_MOCK=true` and `AGENT_PROVIDER=mock`. Its test revision added `VOICE_CLOUD_TRIAL=admission`. Stage B used `APP_PUBLIC_MOCK=false`, `VOICE_CLOUD_TRIAL=live`, `AGENT_PROVIDER=gemini_live`, and `GEMINI_MODEL=gemini-4-live`. Public documentation stays disabled and protected routes still require Firebase employee authentication. Live WSS requires the signed-in employee and an origin-bound single-use ticket. A Firestore transaction limits Cloud Run to one active voice lease and reserves an attempt before every upstream setup. No fallback key, model or provider is configured.

Separate key ownership and Free tier were verified by the user in AI Studio. Secure comparison linked the local key to Secret Manager version 1. The model metadata authorized with that key advertised `bidiGenerateContent`. Independent owner-project lookup was denied by Google. Published rates and the user-reported active quota both indicate 65,000 input TPM for `gemini-4-live`; the user reported a historical peak of 9,380 TPM and no displayed RPM or RPD cap. Effective concurrency has no independent guarantee. No billing action, API key change or write to the Default Gemini Project was performed. [Billing and model evidence](P011_2_1_VOICE_VERIFICATION.md)

## Test evidence

- Managed cloud admission passed ticket expiry, replay, cross-user and wrong-origin rejection, role and plant scope, lease contention and renewal, disconnect recovery, context correction, stale confirmation, and stock preservation. Only one Cloud Run instance marker was observed. [Cloud test evidence](CLOUD_E2E_TEST_REPORT.md)
- Full Python suite with local Firebase emulators returned 100 passed and 10 real-provider opt-in skips. The cloud deployment used the scanned allowlisted image. The frontend unit suite returned 11 passed. The cloud frontend production build and 14-asset scan passed.
- English synthetic audio reached Gemini through tagged Cloud Run WSS and returned native output. The assertion requiring both SOP citations and enterprise activity was incomplete. Hosted synthetic Hinglish audio produced browser playback and a verified C-07 maintenance-history lookup, but its input transcript was inaccurate and the SOP citation assertion failed. The deployment controller returned traffic to mock after the failed check. The initial browser locator failure happened before any Gemini connection. [Measured audio evidence](CLOUD_E2E_TEST_REPORT.md)
- Two hosted signature runs returned live responses. The first displayed the Conveyor Overheating Response SOP and two supporting sources but did not prepare a work order. The final run produced a C-07 work-order draft. It opened a second upstream connection during the interruption scenario, but the browser never observed the C-08 context. The test never submitted the new explicit confirmation. The managed work-order query found no verification receipts, and SP-006 at WH-A-01 still had five available units. The native WOW timeline and correction-related latency are unverified.

## Final state and allowance

Revision `bhashakarya-api-00006-naw` is serving 100% of Cloud Run traffic with `AGENT_PROVIDER=mock`. The updated, mock-compatible Hosting release stays live. Temporary admission and live tags were removed. The durable counter records **5 of 5 upstream attempts** across the English probe, the hosted Hinglish probe and two hosted signature runs. The ledger recorded zero running leases after cleanup. **Zero attempts remain for a live final recording.** An additional live recording would require separate approval for a new bounded allowance, with the existing key and Free tier. An operator can record the deployed mock workflow with the current release.

After rollback, the read-only public API smoke passed and Edge passed four hosted mock checks with two explicitly skipped live tests. A fresh signup attempt returned `ADMIN_ONLY_OPERATION` and persisted no account. Direct authenticated Firestore reads and test writes returned HTTP 403. The pending-file credential scan and `git diff --check` passed.

```powershell
gcloud run services update-traffic bhashakarya-api --to-revisions=bhashakarya-api-00006-naw=100 --region=asia-south1 --project=bhashakarya-hackathon --quiet
gcloud run services update-traffic bhashakarya-api --remove-tags=p01122-live --region=asia-south1 --project=bhashakarya-hackathon --quiet
python scripts/verify_cloud_run.py --project bhashakarya-hackathon --public --read-only
```

Remove a trial tag only when it exists. To restore the backend baseline from before P011.2.2, point traffic at `bhashakarya-api-00003-4q6`. The previous Hosting version is `79d588ab9b329313` and can be restored from Firebase Hosting release history.

## Manual demo and rollback

Sign in on the hosted app as the pre-enrolled synthetic technician. Open Bhasha Live, choose C-07, and select the desired language. For the physical test, choose the intended microphone, allow browser microphone access, use headphones to avoid feedback, and confirm captured speech and audible playback. In live mode only, ask for the approved overheating SOP and inspect the citation before proceeding. For correction, use the isolated work-order scenario in the activation plan and confirm only a fresh, correctly scoped proposal. The automated test uses a synthetic microphone and does not verify physical microphone or speaker performance. Check the durable remaining allowance before recording. [Activation and rollback commands](GEMINI_LIVE_ACTIVATION_PLAN.md)
