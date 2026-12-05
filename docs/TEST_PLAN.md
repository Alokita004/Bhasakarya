# Test plan

Phase 1 verifies repository and document artifacts. P002–P007 add local runtime checks. AUDIT-001 records which outcomes ran on the local stack and which remain planned. [Execution evidence](TEST_EXECUTION_REPORT.md)

| Layer | Tools and evidence |
| --- | --- |
| Dataset | Validate JSON envelopes, IDs, associations, knowledge checksums and all scenario outcomes. Compare repeat imports. |
| Business unit | Pytest table tests for local/remote stock, multi-warehouse ties, shortfall, alternative, critical escalation and unknown; cover quantities, thresholds and role/plant boundaries. |
| API integration | FastAPI test client plus emulators. Verify error envelope, cursor filters, scoped identity, document access and receipt/status agreement. |
| Firebase Emulator | Confirm browser Auth against local project, business collection client denial, privileged server access and seed checks. Race two reservations for the final unit, retry with the same key, verify one committed reservation and an atomic matching audit event. |
| Voice integration | Fixture-based mock streams. Test protocol limits, expired/replayed tickets, dropped sockets, stale audio generation, partial transcripts and context revision races. |
| Frontend components | Test transcript and focus, role visibility, explicit confirm/cancel, state updates, responsive navigation, dark/light contrast and reduced motion. |
| End to end | Browser flow from C-07 to cited answer, work-order commit and visible receipt verified against Firestore. Correct to C-08 mid-response and assert the old action cannot commit. Exercise transfer approvals, unavailable inventory, audit history, and text fallback. |
| Live voice and cloud | Validate real native audio, noisy background/accent handling, source ACLs, live provider outage, and multi-instance reconnect with real configured dependencies. Keep mock and live results separate. |

## Timing protocol

Record scenario, locale, noise condition, provider, origin, run count, outcome and latency percentiles. Use monotonic durations per process. Response latency is last accepted input to first rendered transcript and first audible playback, measured separately. Interruption latency is client interrupt/capture onset to last audible stale output. Execution latency is confirmation submission to visible persisted receipt for a synchronous write. Task completion is first user interaction to correct persisted outcome, with approval wait broken out. Record abandonment, failure and recovery separately. Verify receipt identity and correctness against the database before counting success.

Use comparable tasks for any authorized manual operational baseline, including lookup, entry and wait phases. Document population, repeat counts, time window and instrumentation. Report missing measurements explicitly. Planned demo evidence requires cited answers, real demo writes, timing observations and role/confirmation negative cases. Native audio quality and noisy-environment performance require live testing.

P002 checks fixture structure, byte reproducibility, relationships, PDF text extraction and scenario preconditions. P003 smoke-tests both emulators, authentication, restrictive client rules, fixture read-back and safe repeat seeding. P004 onward tests business outcomes. Future activity checks verify scope, persisted receipt linkage and absence of private reasoning. Optional tests cover unconfirmed or unmatched camera candidates, unpublished and cross-plant knowledge drafts, and Overview highlights with missing or incomparable baselines.

P004/P005 exercise the same REST workflows with in-memory dependencies and a unique Firestore Emulator database. Tests cover real Auth tokens, restricted citations, signed cursors, reservation races, idempotency, approval, receipts, stock picks, context correction and dependency failure. See [the test command](LOCAL_SETUP.md#fastapi-backend).

P006/P007 add frontend component tests and browser workflows against an isolated Firestore Emulator database with real Authentication Emulator users. Browser checks cover draft confirmation and cancellation, receipts, stock requests, supervisor authorization, context correction, sources, failure display, themes and viewport behavior. See the [frontend integration guide](FRONTEND_INTEGRATION_GUIDE.md).

AUDIT-001 adds missing-evidence and retry checks, post-correction recommendation recalculation, dashboard verification after a work order, post-reservation stock read-back, and independent authorization and audit assertions. Keep browser fixtures isolated and reconcile results with persisted state. The [workflow checklist](E2E_WORKFLOW_AUDIT.md#workflow-outcomes) records E2E-01 through E2E-15. Voice-stream regression, timed demo evidence and WOW instrumentation remain open.

## P008.4 voice-to-action

Assert workflow timestamps and evidence from persisted state, enforce owner scoping on draft recovery and status lookups, and exercise quantity correction before confirmation. Read back the dedicated receipt, audit events and business record from the isolated store. Check that a stale draft and an unauthorized review cannot write, and that repeated confirmation preserves the original receipt and stock quantities.

Run regular Python and browser regressions with controlled providers. Run opted-in Gemini speech integration separately with known synthetic English WAVs and named emulator databases. Verify the browser work order through audio capture, tool events, authenticated confirmation, the actual WAV acknowledgement, Overview and the linked record. Physical-device and comparative language verification follow the manual protocol. [P008.4 commands, evidence and manual procedure](VOICE_TO_ACTION_TEST_REPORT.md)

## P008.5 interruption

Check the interruption generation fence, delayed previous-revision tool completion, concurrent confirmation protection and duplicate confirmation after correction. Verify prior and replacement records against isolated Firestore. Run the live synthetic speech protocol separately from default browser regression and compare browser capture timing with provider event timing only within their respective clocks. [Scenario matrix and reproduction](BARGE_IN_TEST_REPORT.md)

## P009 release verification

Keep four evidence layers separate. Run the controlled and emulator regression, real Edge with synthetic audio, native provider interruption probes, and the physical human device procedure. Measure noise with a digital SNR and a recorded control interval. Reconcile database IDs and counts before reporting an operational result. Publish the measured attempts, eligible samples and failures by language and noise level. [Release report](FINAL_E2E_TEST_REPORT.md) · [Benchmark](NOISY_SHOP_FLOOR_BENCHMARK.md)
