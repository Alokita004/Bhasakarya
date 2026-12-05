# P009 verification and demo stabilization

2026-12-03 to 2026-12-04

**NOT READY FOR P010**

The isolated English demo is reproducible with real Gemini. Edge verified interruption, context correction, stale-draft invalidation, fresh confirmation, the corrected receipt and the Overview timeline. This phase found material multilingual and lower-SNR failures. Physical microphone, speaker, echo and audible interruption remain pending human verification.

## Acceptance

| Requirement | Status | Evidence |
| --- | --- | --- |
| Default Python, frontend and Edge regression | VERIFIED | 77 Python, 11 frontend and seven standard Edge scenarios. [Functional report](FINAL_E2E_TEST_REPORT.md) |
| Real English voice and business demo | VERIFIED for synthetic microphone input | Live Edge barge-in and work-order flows, scoped records and actual Gemini acknowledgement. [Functional report](FINAL_E2E_TEST_REPORT.md) |
| Broader synthetic English, Hindi and Hinglish evaluation | VERIFIED execution, FAILED reliability | 30 quiet utterances. Task pass counts were 2/10, 3/10 and 3/10 respectively. [Language report](MULTILINGUAL_EVALUATION_REPORT.md) |
| Noisy correction and detector | VERIFIED execution, FAILED lower-SNR reliability | Actual 15 digital conditions, 9/15 detector misses, no full correction draft in the original trials. [Benchmark](NOISY_SHOP_FLOOR_BENCHMARK.md) |
| Native provider interruption and cancellation | VERIFIED in standalone provider probes | Matching read-only tool cancellation before interruption and turn completion. The gateway still uses the application-level generation guard. [Tool event evidence](../evaluation-results/p009/provider-tool.json) |
| Transaction and scope checks | VERIFIED locally | No benchmark business writes. Confirmed records survived later corrections, and obsolete confirmations were rejected. [Security evidence](SECURITY_VERIFICATION_REPORT.md) |
| Production build | VERIFIED locally | ESLint, TypeScript and Vite build. [Functional report](FINAL_E2E_TEST_REPORT.md) |
| Performance measurement | VERIFIED for digital and application intervals | Separate browser, server, gateway and provider clocks. [Distributions](PERFORMANCE_BENCHMARK_REPORT.md) |
| Physical capture, speakers and acoustic interruption | PENDING MANUAL TEST | [Exact procedure](HACKATHON_DEMO_GUIDE.md#physical-microphone-and-speaker-check) |
| Plant baseline and measured time reduction | BLOCKED on authorized plant or comparable observed participant data | [Collection plan](PLANT_BASELINE_COLLECTION_PLAN.md) · [Impact assessment](BUSINESS_IMPACT_EVALUATION.md) |

## Changes and evidence

The source checkpoint at `.tools/p009/p0085-source.zip` contains 330 baseline source, dataset and documentation files and a SHA-256 manifest. Its archive SHA-256 is `37e316f3186383d32b88e16277d238d3e8059720aa216fa720315cacce59aafa`. A known-configured-value scan passed before archiving. The source tree started on an unborn branch with existing untracked work, so the checkpoint is a local ignored archive and preserves the real Git index.

The phase added loopback port overrides for separate test instances, optional elapsed-time fields in the voice gateway, transcript identifier normalization, a shorter committed-transfer acknowledgement with the same strict verification, and regression assertions for receipt ownership and session reconnection. The scripts under `scripts/p009_*`, the synthetic corpus under `datasets/evaluation/`, and the generated artifacts under `evaluation-results/p009/` drive the repeatable evaluation. The pinned synthesizer and PCM files stay in the ignored tools directory. [Machine-readable evidence](../evaluation-results/p009/README.md)

The local runbook lists the exact startup and fixture cleanup. The evaluation framework records recognized equipment, part and quantity, expected tool, validated citation, correction, action status, elapsed measures, task outcome and transaction safety with denominators. Shared documentation contains no raw participant audio. [Demo procedure](HACKATHON_DEMO_GUIDE.md) · [Recovery](DEMO_RECOVERY_GUIDE.md)
