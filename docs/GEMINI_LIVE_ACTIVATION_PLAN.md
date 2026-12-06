# Bounded cloud Gemini Live activation

The approved key stays in `bhashakarya-gemini-api-key:1`. The model is `gemini-4-live`. AI Studio showed the owner project on Free tier, an input rate limit of 65,000 TPM, a previous peak of 9,380 TPM and no listed RPM or RPD cap. These are the operator's observations. Metadata accepted the matched key. Effective concurrency and model availability under load require a live check. [Credential evidence](P011_2_1_VOICE_VERIFICATION.md)

## Ordered release

1. Build and scan the allowlisted runtime image. Check a zero-traffic mock candidate before assigning it service traffic. Preserve the service account, exact origins, request-based billing, 0–2 instances and pinned secret.
2. Set `VOICE_CLOUD_TRIAL=admission` only on a zero-traffic mock revision. The two enrolled synthetic employees used for admission tests must present both a Firebase token and their origin-bound, single-use ticket in `session.start`. Verify the cloud ledger before issuing a provider request. The admission trial sends a mock session-ready frame and never invokes Gemini.
3. If the admission and authorization checks pass, prepare a zero-traffic live candidate with `VOICE_CLOUD_TRIAL=live`, `APP_PUBLIC_MOCK=false`, `AGENT_PROVIDER=gemini_live`, and `GEMINI_MODEL=gemini-4-live`. Public REST hardening remains active. Live WSS is limited to the enrolled `demo-a-01` synthetic technician. The candidate emits no paid fallback, disables alternate Gemini text and voice-acknowledgement routes, and reserves a slot in the Firestore budget before each upstream connection attempt. The fixed trial budget allows five attempts across revisions and instances. The lease allows one active socket, renews within a 180-second hard limit, and stops on a failed renewal. Invalid auth, quota or provider errors stop the run.
4. Validate one read-only synthetic voice turn on the zero-traffic candidate before any promotion. Deploy the browser bundle with Firebase ID-token binding only when needed for the live revision, then verify HTTPS and WSS from Firebase Hosting. Preserve the production stock fixtures. Stop on a failed mandatory gate and keep or restore the mock revision.

## Immediate rollback

```powershell
gcloud run services update-traffic bhashakarya-api --to-revisions=bhashakarya-api-00006-naw=100 --region=asia-south1 --project=bhashakarya-hackathon --quiet
gcloud run services update-traffic bhashakarya-api --remove-tags=p01122-live --region=asia-south1 --project=bhashakarya-hackathon --quiet
python scripts/verify_cloud_run.py --project bhashakarya-hackathon --public --read-only
```

If the shared-admission mock is unhealthy, use `bhashakarya-api-00003-4q6=100` instead. After verification, remove the `p01122-admission` tag to close the test route. Remove a tag only when it exists. These changes preserve revisions and Firestore data. A hosting-only rollback can restore version `79d588ab9b329313` in Firebase Hosting release history if the compatibility release causes a regression.

## P011.2.3 proposed retest, awaiting approval

The existing P011.2.2 budget `voice_admission/p011-2-2-live-budget` remains exhausted at five. Before any retest, obtain separate approval for at most three actual upstream connections. After approval, give the reviewed recovery artifact a separate fixed Firestore budget document `voice_admission/p011-2-3-live-budget` with cap three in `VoiceTickets.reserve_trial_connection`. Keep the previous document unchanged. Test the fourth rejection on the emulator, scan the immutable artifact, and stage it at zero traffic with `VOICE_CLOUD_TRIAL=live`, `APP_PUBLIC_MOCK=false`, `AGENT_PROVIDER=gemini_live`, `GEMINI_MODEL=gemini-4-live`, and `GEMINI_API_KEY` pinned to `bhashakarya-gemini-api-key:1`. Retain the same runtime identity, synthetic employee, one active lease, 180-second ceiling and exact Hosting origins. Keep mock as ordinary public traffic until the tagged candidate passes health and security checks.

Count initial and correction generations separately because the gateway opens a new upstream connection for each. Use attempts one and two in the same authenticated socket. The first plays the C-07 response and prepares the original draft. The second verifies interruption and evidence ordering, resolves and validates the correction, and completes one isolated authorized work order without touching baseline stock. Capture phase timestamps and accepted or rejected tool results without raw speech. Keep attempt three for a single live physical-microphone turn or recording. A separate complete two-generation signature rehearsal would require additional approval. Restore mock traffic and remove the temporary live tag on a failed invariant, unexpected provider error, or when the allowance is used. [Recovery evidence](P011_2_3_RECOVERY_REPORT.md)

After approval and review of the new counter, create `.tools/p01123-live.yaml` from `infrastructure/cloud-run.env.yaml` with the live settings above. Replace `<reviewed-image-reference>` with the digest of the inspected image in the existing Artifact Registry. The following commands stage the live candidate and restore the current fallback. They do not reset either budget document.

```powershell
gcloud run deploy bhashakarya-api --project=bhashakarya-hackathon --region=asia-south1 --image='<reviewed-image-reference>' --env-vars-file=.tools/p01123-live.yaml --service-account=bhashakarya-backend@bhashakarya-hackathon.iam.gserviceaccount.com --update-secrets=GEMINI_API_KEY=bhashakarya-gemini-api-key:1 --port=8080 --cpu=1 --memory=512Mi --concurrency=10 --min=0 --max=2 --timeout=900s --cpu-throttling --no-traffic --tag=p01123-live --quiet
gcloud run services update-traffic bhashakarya-api --to-revisions=bhashakarya-api-00020-bub=100 --region=asia-south1 --project=bhashakarya-hackathon --quiet
gcloud run services update-traffic bhashakarya-api --remove-tags=p01123-live --region=asia-south1 --project=bhashakarya-hackathon --quiet
```
