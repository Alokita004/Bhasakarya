# P011.2.2 cloud end-to-end evidence

## Managed admission and authorization

The zero-traffic mock revision `bhashakarya-api-00008-saf` performed the cloud admission tests against the managed `(default)` database using two existing synthetic employees. The test observed the same gateway marker `3c6f314f08a1` for admission and reconnect. This was a same-instance Cloud Run test with real managed Firestore contention. Two independent Firestore clients had already covered the shared-state behavior in the local emulator. Separate Cloud Run instances were not independently observed.

| Check | Observed cloud result |
| --- | --- |
| Ticket issuance, expiration and replay | Authorized issuance succeeded. An expired ticket and repeated use were denied. |
| Origin, Firebase and ownership | Unapproved origin was denied before upgrade. Missing Firebase token and use of the technician's ticket by the supervisor were denied. The technician could not issue a ticket for the supervisor's context. |
| Atomic concurrency | Concurrent claims of the same ticket produced one winner. The second employee could not obtain an active lease while the first held the service slot. |
| Renewal, close and expiry | The cloud ledger showed the same lease ID and a later expiration after renewal. Normal and abrupt TCP closure released the lease. An injected, already expired lease for the isolated test employee did not block recovery. |
| Context correction and replay boundary | C-07 to C-08 invalidated the isolated draft. An old voice ticket and confirmation were rejected. Reconnect with the new context version succeeded. |
| Role, plant and stock | Technician access to the supervisor queue and another plant was denied. The baseline SP-006 quantity was unchanged during admission testing. |

The mock admission probes made zero Gemini requests. The live test budget is separate from mock admission.

## Native cloud audio

The first zero-traffic verification against `bhashakarya-api-00009-ceb` sent a 6.6-second synthetic English WAV over authenticated WSS, opened a real Gemini provider connection and received native output audio. The stricter combined assertion for audio, citations and enterprise events was incomplete. The test made no business confirmation and recorded no receipt.

| Sample count | Metric | Observed value |
| --- | --- | --- |
| 1 | Firebase-authenticated WSS ready | 438 ms |
| 1 | Gemini upstream setup | 826.09 ms |
| 1 | First model audio after input end | 813 ms |
| 1 | First model audio after first sent frame | 7,735 ms |

These are application timestamps from a synthetic streaming client. They do not measure physical microphone or speaker latency.

Hosted Edge captured a synthetic Hinglish clip through Web Audio and the app's AudioWorklet. The browser played real 24 kHz PCM from Gemini and displayed tool activity for C-07 equipment and maintenance history. The UI transcript misrecognized part of the speech and the model returned the verified T-1005 ticket without an SOP citation. That check failed its citation assertion. The earlier Edge locator failure ended before a provider connection. No Hindi-only verification was performed in those runs.

## Signature workflow trials and final stock check

| Hosted synthetic test | Observed result |
| --- | --- |
| First work-order interaction | Real audio, C-07 tool activity and three displayed source passages, including the Conveyor Overheating Response SOP. The interaction did not produce the expected draft. |
| Final focused interruption | A C-07 work-order draft appeared and the prototype consumed two upstream attempts. The equipment remained C-07 after the correction clip, so the fresh confirmation was never submitted. No verified playback-stop duration or provider interruption event was captured for this trial. |
| Persisted result | Zero work orders matching the synthetic verification marker. No receipt or new verified WOW timeline. SP-006 / WH-A-01 retained five available units. |

All five provider attempts were used across the four cloud voice runs. The failed initial Edge equipment locator consumed no model attempt. Cloud Run traffic returned to mock revision `bhashakarya-api-00006-naw`, temporary revision tags were removed, and zero leases remained. Hindi-only audio, physical audio, and separate Cloud Run instance behavior remain unverified.

## P011.2.3 mock recovery follow-up

Revision `bhashakarya-api-00022-wom` replayed a deterministic correction call before its transcript through authenticated cloud WSS and managed Firestore. An interrupted first generation gave way to generation two. The old draft was invalidated at C-08 revision 1, stale confirmation was denied, and reconnect recovered the corrected context. Fresh confirmation produced one synthetic work order and the same idempotency key returned the same receipt. Managed readback showed quantity two in the corrected context and unchanged baseline stock. The temporary test route was removed. Public traffic now serves mock revision `bhashakarya-api-00020-bub`. No Gemini inference ran. [Recovery details](P011_2_3_RECOVERY_REPORT.md)

## Final-release bounded live verification

The release promoted `bhashakarya-api-00024-gug` after a synthetic, single-turn English WSS probe returned 80 native audio frames, three citations and two activity events. Authenticated source reads, protected web and socket routes, managed modules and the prior C-08 receipt were verified. The attempted live correction ended during its first generation without a new draft or context transition. Real browser audio playback was verified on the earlier P011.2.2 hosted trial. This release's automated hosted browser tests do not consume the operator's locked recording slot. [Final release evidence](FINAL_RELEASE_REPORT.md)
