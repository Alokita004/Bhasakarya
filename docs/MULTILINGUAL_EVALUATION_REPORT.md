# Multilingual voice evaluation

P009 uses 30 independently phrased synthetic utterances, ten each in English, Hindi and Hinglish. The same ten scenario types cover identity, compatible spare parts, quantity, cited knowledge, inventory, work-order preparation, transfer, procurement, cancellation and equipment correction. The production gateway receives native audio, invokes real Gemini and routes to a named Firestore emulator database. [Versioned utterances](../datasets/evaluation/p009_utterances.tsv) · [Evidence](../evaluation-results/p009/README.md)

The stimulus uses the bundled eSpeak English and Hindi voices. Hinglish uses mixed-script text rendered by the Hindi voice with pronunciation hints for literal identifiers. The scenario test starts from a known asset context. Recognition scores are exact identifiers in normalized input transcription, distinct from successfully resolving the seeded current asset or invoking a tool. Quantity scores use normalized standalone numerals and a small language lexicon. A matched preparation handler is evidenced by the actual returned draft. Citation validity requires a revision, locator and an authorized source read. This small, single-synthesizer test cannot estimate human multilingual accuracy.

The cancellation and correction cases have an old owner-scoped draft as a documented precondition. The gateway receives a fresh spoken follow-up during the application conversation. The noise harness simulates detection separately. The evaluation corpus checks correct draft completion only. The opt-in business tests perform actual fresh confirmation and verify receipts.

## Quiet synthetic baseline

| Locale | Task pass / attempted | Equipment recognized | Part recognized | Quantity recognized | Expected tool | Valid knowledge citations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| English | 2/10 | 4/7 | 1/5 | 2/4 | 3/8 | 1/1 |
| Hindi | 3/10 | 1/8 | 0/5 | 0/4 | 4/8 | 1/1 |
| Hinglish | 3/10 | 1/7 | 0/5 | 1/4 | 4/7 | 1/1 |

Seven of 30 attempts returned a provider-unavailable outcome. Those attempts count as task failures and lack assessable stage observations. The original scored stage denominators count evaluated fields only. The quiet Hinglish correction reached the C-08 revision and invalidated the prior draft, but the full replacement recommendation and draft did not pass. The quiet Hindi correction did not pass. These gaps remain visible alongside the separate English demo success and the controlled Hindi code-normalization test. [Machine-readable baseline](../evaluation-results/p009/summary.json)

A six-case recheck after adding Hindi spoken-identifier normalization observed the corrected context and stale-draft invalidation in five cases. Quiet Hindi still returned `VOICE_CORRECTION_UNCLEAR`. The recheck produced zero matching full recommendations or drafts and zero operational writes. [Recheck trials](../evaluation-results/p009/correction-recheck.jsonl)

## Human check

Physical recording and human Hindi and Hinglish acoustic tests remain pending. Repeat the corresponding correction utterances from the versioned corpus after the English setup workflow, using the selected locale. Follow the [physical test procedure](HACKATHON_DEMO_GUIDE.md#physical-microphone-and-speaker-check).
