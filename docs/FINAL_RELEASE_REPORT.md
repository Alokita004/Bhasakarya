# Final BhashaKarya release

Release work took place on December 6, 2026 in `bhashakarya-hackathon`, Mumbai (`asia-south1`).

**CONDITIONALLY READY FOR HACKATHON SUBMISSION.** The hosted release serves bounded real Gemini Live for the enrolled Technician account. The simpler native SOP voice turn passed. The live interruption-to-transaction path remains unverified. Two verification attempts are spent and one physical recording attempt remains locked.

- [Public application](https://bhashakarya-hackathon.web.app)
- [Backend health](https://bhashakarya-api-5nxaxf5zsa-el.a.run.app/health)
- [Public repository](https://github.com/Alokita004/Bhasakarya)
- [Three-minute recording and private login instructions](FINAL_DEMO_SCRIPT.md)

## Production and controlled live evidence

The original live release was Cloud Run revision `bhashakarya-api-00024-gug`, image `sha256:49ffd3602e1c7897a21af8788d6b6e5201d783b5dc4b1afcac4dc2cc34564735`. The judge-access revision below supersedes it and uses the same `AGENT_PROVIDER=gemini_live`, `VOICE_CLOUD_TRIAL=live` and `GEMINI_MODEL=gemini-4-live` settings. The stable mock rollback target is `bhashakarya-api-00020-bub`. Hosting release `1796525441941000` supplies the existing Firebase Auth and WSS-compatible browser bundle. Managed Firestore `(default)`, the attached keyless identity, exact Hosting origins and Secret Manager version 1 were preserved. The Free tier is based on the operator's AI Studio verification and the earlier in-memory credential match. No billing, key or infrastructure service changes were made.

| Approved use | Observed result |
| --- | --- |
| First verification connection | Authenticated Cloud Run WSS and Gemini setup succeeded. The client then waited 30 seconds for additional frames and timed out. Firestore retained C-07 revision 0 and showed no new draft. The new release budget recorded one attempt. No second correction generation opened in this run. |
| Second verification connection | Read-only synthetic English audio returned 80 native PCM frames, three source citations and two agent activity events. First model audio arrived 969 ms after input end in one digital sample. The initial verifier tried to parse a document response as JSON. A separate authenticated C-07 search resolved four source-document URLs successfully. It used no Gemini attempt. |
| Third connection | Reserved for the operator. The persisted counter locks this slot by default and never permits a fourth attempt. No automated browser or post-deploy verification spends it. |

The final live C-07 to C-08 workflow remains unverified. The prior controlled managed-cloud mock correction advanced to revision 1, invalidated the obsolete draft, rejected stale confirmation, and produced work order `record-act-6017031f42ba1d1f60406f4ba429f803`. A replay returned that same receipt. The managed C-08 context retained quantity two and baseline SP-006 stock remained at five units. No new live transaction or WOW timing was produced in the final release tests. [Correction evidence](P011_2_3_RECOVERY_REPORT.md) · [Cloud E2E evidence](CLOUD_E2E_TEST_REPORT.md)

## Release verification and limitations

The emulator suite passed 105 Python tests with 10 explicit live-provider skips. It checks shared admission, the locked recording slot, the hard three-attempt ceiling, stale action rejection and repository behavior. Prior same-source frontend checks passed 11 unit tests and the production cloud build. Hosting assets are unchanged by the final backend release. The candidate and public live smokes passed role and plant boundaries, work orders, transfers, inventory, procurement, dashboards, audit, source retrieval and authentication. Hosted Edge passed six production checks across the base and targeted runs and skipped two spending opt-ins. The protected WSS path passed origin and token checks without consuming inference. The recording slot permits one provider connection. A physical microphone, physical speaker latency, Hindi-only cloud audio and shop-floor performance remain unchecked.

The public source repository owner is `Alokita004`, visibility is public, and the default branch is `main`. The owner explicitly approved the final push. Source publication uses a regular fast-forward update after scanning the working snapshot, pending changes, local Git history and generated frontend assets. Local environment credentials, debug output and the DPAPI vault are excluded.

## Judge voice verification

Cloud Run revision `bhashakarya-api-00027-lej` serves 100% of public traffic. The candidate tag was removed. Firebase sign-in, Plant A Technician boundaries, authenticated voice admission and concurrent connection denial passed on the candidate and public endpoints without opening a Gemini connection. A subsequent hosted Edge test using the dedicated judge login and synthetic English microphone input received native PCM audio, played it through the browser, and returned a cited SOP. It used one of the 20 judge attempts. The recording ledger remained at two consumed attempts and one locked reservation throughout. The existing project-level Free-tier quota still applies to both users. [Gemini 4 Live pricing](https://ai.google.dev/gemini-api/docs/pricing#gemini-4-live)

## Rollback

Close any open demo voice connection. To prevent another recording attempt, lock recording, then restore mock traffic. Confirm the served provider with the read-only smoke. Keep the existing release image, Hosting bundle and deployed database intact.

```powershell
& ./.venv/Scripts/python.exe scripts/final_demo_controls.py recording close
gcloud run services update-traffic bhashakarya-api --to-revisions=bhashakarya-api-00020-bub=100 --region=asia-south1 --project=bhashakarya-hackathon --quiet
& ./.venv/Scripts/python.exe scripts/verify_cloud_run.py --project bhashakarya-hackathon --public --read-only
```

If a temporary live tag still exists, remove it from the existing Cloud Run service. A later judge test requires an exact newly authorized allowance and an enrolled operator. Keep the database-backed ceiling and existing Free-tier credential. A consumed recording slot never resets on disconnect or redeploy.
