# P009 end-to-end verification

2026-12-03 to 2026-12-04 · Windows, Microsoft Edge, loopback Firebase emulators, FastAPI, Vite and Gemini Developer API

## Reproduced P008.5 baseline

P008.5 recorded 77 Python passes, 11 frontend passes and seven standard Edge passes. P009 reproduced those default counts and reran the real browser barge-in scenario. Its wire evidence showed the same authenticated application session, generation 2, C-07 → C-08 and revision 0 → 1. Edge disabled the old proposal, required a fresh confirmation, rendered the replacement receipt and linked the Overview timeline to the SP-006 reservation. P008.5 separately matched a committed two-unit reservation at WH-A-01 and verified that the previous transfer had no business record. [P008.5 baseline](BARGE_IN_TEST_REPORT.md) · [P009 evidence](../evaluation-results/p009/README.md)

The 80 ms result is a browser clock interval from the first qualifying microphone frame to issuing stop commands over scheduled Web Audio sources. The detector decision to issuing stop commands rounded to 0 ms in the observed run. This is different from speaker acoustic latency, native provider event timing and backend context recovery. [Performance report](PERFORMANCE_BENCHMARK_REPORT.md)

The fresh P009 isolated sensor Gateway test verified that the C-07/SP-001 transfer action `act-5ca54d6d6ba669957bb74b4935abebee` had no operational record and its stale confirmation failed. Fresh confirmation returned the C-08/SP-006 receipt `record-act-e0f01ec6f5dce67e44160c0caa65ea67`. [Machine-readable business trial](../evaluation-results/p009/browser-and-transaction.json)

A separate P009 Edge run started with the exact C-07/SP-001 temperature-sensor transfer. It displayed the old transfer draft, accepted the spoken C-08 correction, invalidated it, displayed the freshly confirmed replacement receipt and opened the Overview timeline. It passed in 1.5 minutes including startup. Captures are under `.tools/p009/live-sensor`.

## Functional coverage

| Outcome | Verification layer |
| --- | --- |
| Firebase sign-in, roles and authorization | Seeded Auth tokens, default Edge sign-in and role gates, scoped backend test identities |
| Overview, equipment, Knowledge Base | Edge navigation and error handling, scoped backend retrieval and source version read-back, real Gemini text and live browser tool flow |
| Local reservation | Isolated Firestore quantity/receipt assertions and live browser corrected reservation |
| Remote transfer and procurement | Edge confirmation and record UI, live gateway and backend queued state and authorized approval |
| Work-order creation | Edge explicit confirmation, committed receipt and real WAV acknowledgement |
| Approved alternatives and request status | Controlled and Firestore dispatcher recommendations and business record lookup, with live text execution evidence |
| Supervisor approval and rejection | Edge supervisor workflow and controlled backend decision enforcement |
| Cancellation, expiry and invalidation | Scoped API state tests, terminal-state rejection and UI obsolete-card checks |
| Context correction, duplicate confirmation and concurrent stock | Concurrent Firestore and memory transactions, exact receipt read-back and live C-08 workflow |
| Backend and provider failure recovery | Edge API failure and mic-denied UI, controlled Gemini provider failure interpreter, no simulated success |
| Session reconnection | Scoped socket and new ticket test, same session at verified updated revision |
| WOW Moment and workflow replay | Edge tests open the actual receipt from the persisted corrected timeline |
| Responsive dashboard, navigation and Settings | Standard Edge desktop and mobile viewports, isolated dark/light preference checks |
| Production frontend | ESLint, TypeScript, Vite build and component/audio unit suites |

Manual physical microphone, echo, speaker, repeated human speech and physical stop latency remain pending. See the exact device steps in the [demo guide](HACKATHON_DEMO_GUIDE.md#physical-microphone-and-speaker-check). The [security report](SECURITY_VERIFICATION_REPORT.md) separates the operational checks from the provider bench. Final standard Edge screenshots are available locally under `.tools/p009/screens`, including desktop, mobile, the supervisor queue and receipt.

## Test-run differences resolved

The first combined live Edge run passed barge-in and text and failed two test setup assumptions. The uninterrupted-voice assertion expected a literal word from a different microphone fixture. The work-order check reused the barge-in employee, whose successful corrected workflow legitimately took precedence on Overview. The checks now assert the expected equipment identifier and use a separate work-order owner. All four then passed.

The first all-flags Python run reported 77 passed, five skipped and five failed. The live text test had required a second discretionary draft solely to test denial and cancellation. That precondition now uses the authenticated draft API after the test has already verified real model drafting. The sensor scenario had committed successfully but the shared fixture clock tied it with a previous corrected workflow. It now advances the test clock for the new commit. Three material failures included provider rejection or an unavailable acknowledgement. They are recorded separately from transaction validation.

The serial real Python rerun passed four of five cases. The transfer drafted correctly, required supervisor approval, committed and produced its receipt. Its committed voice response failed strict transcript verification. After shortening the English sentence, one full voice retest timed out during draft generation. On 2026-12-04 the targeted retest used the real proposal service with controlled input and actual Firebase supervisor approval. Both the queued and committed Gemini acknowledgements returned verified PCM WAVs. That isolated acknowledgement case passed in 19.85 seconds. A single post-fix pass covering every transfer stage through spoken input remains unverified.

The final local demo login, Swagger, health and readiness endpoints returned HTTP 200 on 2026-12-04. [Local demo](http://127.0.0.1:5174/login) · [Run ledger](../evaluation-results/p009/test-runs.json)

## Repeat

```powershell
. ./scripts/demo_env.ps1
$env:BHASHA_DEMO_PASSWORD = (Get-Content .tools/demo-password.txt -Raw).Trim()
$env:BHASHA_RUN_EMULATOR_TESTS = '1'
$env:BHASHA_RUN_BACKEND_EMULATOR_TESTS = '1'
$env:NO_PROXY = '127.0.0.1,localhost'
& ./.venv/Scripts/python.exe -m pytest -q --tb=short --junitxml=.tools/p009/python.xml
npm --prefix frontend run lint
npm --prefix frontend test
npm --prefix frontend run build
$env:BK_E2E_BACKEND_PORT = '8002'
$env:BK_E2E_FRONTEND_PORT = '5175'
npm --prefix frontend run e2e
```

Opt in to `BHASHA_RUN_GEMINI_AGENT_TESTS=1`, `BHASHA_RUN_VOICE_ACTION_TESTS=1` and `BHASHA_RUN_BARGE_TEST=1` for the live Python cases. Set `BHASHA_BARGE_SENSOR=1` for the transfer variant. The [P008.4 audio fixture guide](VOICE_TO_ACTION_TEST_REPORT.md) and [P008.5 fixture guide](BARGE_IN_TEST_REPORT.md#reproduction) describe the ignored inputs. Use the same live Edge flags from those guides and distinct loopback ports when a demo is already running.

For the isolated live transfer acknowledgement retest, also set `BHASHA_TRANSFER_ACK_ONLY=1` and select `real_voice_material_workflows and firestore and transfer` with pytest `-k`. For the exact temperature-sensor Edge variant, set `BK_BARGE_LIVE=1` and `BK_BARGE_SENSOR=1` with the synthetic sensor fixture described in the [barge-in test report](BARGE_IN_TEST_REPORT.md#reproduction) and select the real barge-in test.
