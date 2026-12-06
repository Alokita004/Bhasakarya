# P011.2.3 interruption and context-correction recovery

**READY FOR FOCUSED LIVE RETEST.** Deterministic tests and the cloud mock workflow passed. A separate approval is required for the new live allowance and physical recording.

## Reconstructed hosted failure

Timeline combines Cloud Run request logs, managed Firestore and the retained P011.2.2 browser assertions. Times are IST on December 6, 2026. The browser error-context directory was reused by the post-rollback smoke, so the failed run has no retained raw frame trace.

| Time or order | Evidence |
| --- | --- |
| 08:28:15.340 | Hosted context creation returned 201. Firestore created the C-07 context at 08:28:15.654, revision 0. |
| 08:28:16.324 | Authenticated ticket request returned 201. |
| 08:28:17.140 | Cloud Run upgraded the WSS request with HTTP 101. The browser used `session.ready`, `input.ready`, and generation-one playback. Successful admission and provider setup are required for those frames. |
| 08:28:32.891 | Firestore persisted and audited the original C-07 draft. Its events show user input, equipment identification, two knowledge retrieval events, draft preparation and confirmation requirement. A separate hosted signature run displayed three cited passages, including the overheating SOP. |
| Following playback | The browser supplied the synthetic correction clip. The shared budget advanced twice during this final signature run. That is evidence the backend began reserving a second upstream connection, which requires the gateway to accept the interruption and advance the turn. The budget is reserved before connect and does not by itself prove that Gemini accepted the second setup or received the complete correction. |
| 08:28:54.822 | Last Firestore update to the affected context left C-07 at revision 0. No `context_corrected` or `action_invalidated` event for this session appeared. |
| After the 69.522-second WSS request | The browser still showed C-07. No corrected draft, confirmation, business record or receipt was found. Baseline SP-006 inventory stayed at five units. |

The first missing authoritative milestone is a successful correction tool transaction and revision advancement. Provider transcription, exact correction PCM delivery, correction tool ordering or response, cancellation, and actual playback-stop timing cannot be recovered from the historical logs. No general gateway failure category was logged for the request. The previously successful local fixture used a different correction utterance, isolated emulator Firestore, and instrumented browser frames. It verified a replacement turn even when the provider emitted no native interruption event. [Prior local verification](BARGE_IN_TEST_REPORT.md) · [Hosted trial evidence](CLOUD_E2E_TEST_REPORT.md)

## Reproduced defect and change

`outgoing` dispatched the correction tool before accounting for user transcription in the same message or in subsequent messages. `AgentTools._correct` correctly requires authoritative speech evidence. If `correct_voice_context` arrives first, it can reject a valid correction as `VOICE_CORRECTION_UNCLEAR` even when the supporting transcript follows. Gemini documents no guaranteed ordering for input transcription. A deterministic provider reproduced this order. This defect explains a possible hosted failure mechanism. The original run lacked frame telemetry to prove it was the sole cause. [Gemini Live API message ordering](https://aistudio.google.com/api-reference/live#BidiGenerateContentServerContent)

`backend/app/ws/voice.py` now records user transcripts before dispatch, gives a correction up to 1.25 seconds and 12 incoming messages for independently delivered evidence, and reuses the existing speech checks. A cancelled call is discarded. Missing or ambiguous evidence receives the existing refusal. The gateway fences old tool output during interruption and emits event names, generation numbers, audio-frame counts and evidence flags without logging PCM, tokens, tool arguments or transcript text. Draft invalidation, current-version checks and confirmation still use the existing Firestore transactions.

The zero-traffic mock admission verification provides controlled provider packets with no Gemini calls. The probe takes an authorized target and quantity and uses the real gateway and authenticated business services. Its synthetic playback timing is excluded from persisted workflow highlights. Production mock mode keeps native voice disabled.

## Deployment and rollback

The corrected image `sha256:1aca11f6160428a7093efdd8771070486a95eae89e3a834f35fd1755086b740d` passed allowlisted build-context and secret checks. Public revision `bhashakarya-api-00020-bub` passed mock preflight before promotion. The separately tagged, zero-traffic mock revision `bhashakarya-api-00022-wom` was reserved for protocol verification. Public fallback continues on Hosting release `1796525441941000` with the existing Firebase Authentication, Firestore, and keyless Cloud Run identity. The exhausted P011.2.2 counter remains untouched.

Local regression with Firebase emulators passed **105 tests** and skipped 10 live-provider opt-ins. The new deterministic WSS regression passed in memory and in Firestore. Existing regressions covered stale tool completion, generation-fenced late audio, explicit confirmation, corrected quantity, cross-plant denial and duplicate transaction prevention. Vitest passed **11 tests**. The unchanged production browser source built successfully, and the 14 generated assets passed the redacted credential scan. Firebase Hosting was kept on the existing release.

The managed Firestore mock run received `playback.stop` for generation 1, accepted generation 2 with transcription arriving after the correction tool call, advanced to C-08 at revision 1, and invalidated the earlier proposal. A fresh connection recovered revision 1. The old confirmation returned HTTP 409. Fresh explicit confirmation created synthetic work order `record-act-6017031f42ba1d1f60406f4ba429f803`; replay returned the same receipt. Readback verified the corrected conversation quantity of two, work-order equipment C-08, and five available SP-006 units. The probe excluded simulated playback timing from the WOW highlight. Temporary tags were removed and `bhashakarya-api-00020-bub` serves 100% of traffic. The old live counter still reads five, with zero active leases and zero new provider attempts.

Hosted Edge passed five checks, including opening the corrected C-08 work-order receipt from the hosted UI, and skipped both live opt-in cases. The first receipt browser check failed because the open record dialog hid the navigation landmark used by the sign-in helper. Signing in before opening the receipt verified the deployed page without creating a duplicate work order.

```powershell
gcloud run services update-traffic bhashakarya-api --to-revisions=bhashakarya-api-00006-naw=100 --region=asia-south1 --project=bhashakarya-hackathon --quiet
python scripts/verify_cloud_run.py --project bhashakarya-hackathon --public --read-only
```

For recording today, use the hosted mock application for sign-in, stock, source citations, explicit confirmation and the recovered work-order record. Label it as mock. The separate P011.2.2 evidence documents real native Gemini audio and browser playback. Use it only as prior native audio evidence. Physical verification after approval should use an actual microphone and headphones, check audible response and interruption, and confirm that the corrected revision appears before confirming a replacement draft. [Focused live retest and fallback](GEMINI_LIVE_ACTIVATION_PLAN.md)
