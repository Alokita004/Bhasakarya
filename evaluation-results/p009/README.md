# P009 evaluation evidence

The corpus is versioned under [datasets/evaluation](../../datasets/evaluation/p009_utterances.tsv). JSON and CSV files in this directory contain synthetic test outcomes and timing measurements. Pixel and terminal captures stay in ignored workspace directories. The benchmarks use isolated emulator records. There is no human audio or participant identity in these results.

- `quiet.jsonl` and `noise.jsonl` record stage-level results per utterance. Null cells are inapplicable or unavailable. Failed connection rows remain in the task denominator.
- `correction-recheck.jsonl` contains six additional quiet and 20 dB trials after the transcript-normalization guard change. The baseline distributions remain separate.
- `gate.json` records production browser detector replay over digital mixes. Forced Live gateway barge and offline detector performance are separate layers.
- `provider-auto.json` and `provider-tool.json` record standalone provider event order and elapsed times.
- `provider-auto-repeat.json` records continuation and checks for old-turn audio after the interruption event. `browser-and-transaction.json` captures actual confirmed demo evidence.
- `summary.json` and `performance.csv` summarize runs with explicit denominators.
- `test-runs.json` records regression totals, the isolated transfer acknowledgement result and transaction ordering.
- The [physical device template](physical-device-template.csv) and [plant study template](plant-baseline-template.csv) are blank instruments for future authorized measurements.
