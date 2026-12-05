# Controlled shop-floor noise benchmark

This test digitally mixes synthetic motor hum, a filtered conveyor-texture signal, periodic machinery impacts and two offset synthetic conversation tracks. It compares quiet, 20, 10, 5 and 0 dB signal-to-noise ratios for one correction utterance in each language. It does not measure workplace sound pressure.

For target SNR, scale noise RMS to speech RMS divided by `10^(dB/20)`. The RMS window uses 20 ms frames whose foreground speech exceeds 7% of the peak. Apply the same gain to both stems for a combined peak no greater than 0.92 full scale, then quantize to mono 16 kHz PCM16. Measure achieved SNR from the separately quantized stems using the same foreground frames. A seed of 901 makes the noise bed repeatable. Background begins two seconds before speech and persists through the utterance and its trailing silence.

The same production detector is run offline. It receives the first second as calibration and then sees one second of noise-only playback before the utterance. Report false interruptions per control window and misses across correction stimuli. The authenticated gateway correction runs inject the barge protocol event so that provider recognition and business correctness can be evaluated even when the offline detector misses. Their correction audio preserves pre-speech noise. A forced gateway trial is not an acoustic end-to-end success.

No operational transaction is authorized from audio in this batch. The separate confirmed demo verifies the transaction boundary and real receipt. [Raw outcomes and achieved SNR](../evaluation-results/p009/README.md)

| Condition | False-trigger windows | Missed detections | Corrected context by forced gateway | Full draft task |
| --- | ---: | ---: | ---: | ---: |
| Quiet | 0/3 | 0/3 | 1/3 attempted | 0/3 |
| 20 dB | 0/3 | 0/3 | 3/3 | 0/3 |
| 10 dB | 0/3 | 3/3 | 2/3 | 0/3 |
| 5 dB | 0/3 | 3/3 | 1/3 | 0/3 |
| 0 dB | 0/3 | 3/3 | 1/3 | 0/3 |

The detector missed nine of fifteen synthetic correction stimuli. A false-trigger count of zero covers fifteen one-second control windows. Fresh-read business records matched the original isolated fixture IDs after all 42 baseline Gateway trials. Stronger noise, recognition errors, and incomplete recommendations prevented a successful full draft in this sample. Moderate and strong noise performance failed the verification target.

The measured SNR was 20.000, 10.000, 5.000 or 0.000 dB to the stored 0.001 dB resolution for each of the corresponding three mixes. The subsequent six-trial quiet and 20 dB recheck is separate from this baseline table. [Recheck evidence](../evaluation-results/p009/correction-recheck.jsonl)

## Reproduce

Run from the workspace root. The speech dependency lives only under the ignored tools directory. [eSpeak NG language support](https://github.com/espeak-ng/espeak-ng/blob/master/docs/languages.md)

```powershell
& ./.venv/Scripts/python.exe -m pip install --no-deps --only-binary=:all: --target .tools/p009/vendor espeakng-loader==0.2.4
$env:PYTHONPATH = (Resolve-Path .tools/p009/vendor).Path
& ./.venv/Scripts/python.exe scripts/p009_audio.py
node --experimental-strip-types scripts/p009_gate.mjs
```

Keep the Firebase emulators active and start the isolated API in a separate terminal:

```powershell
. ./scripts/demo_env.ps1
$env:AGENT_PROVIDER = 'gemini_live'
$env:BK_E2E_BACKEND_PORT = '8011'
$env:BK_E2E_FRONTEND_PORT = '5184'
$env:BK_E2E_DATABASE = 'test-p007-' + [guid]::NewGuid().ToString('N').Substring(0,16)
& ./.venv/Scripts/python.exe scripts/frontend_e2e_api.py
```

Run the evaluator from another terminal. The four result filenames in this directory are overwritten by their corresponding commands. Preserve existing evidence before repeating if needed.

```powershell
& ./.venv/Scripts/python.exe scripts/p009_live.py quiet
& ./.venv/Scripts/python.exe scripts/p009_live.py noise
& ./.venv/Scripts/python.exe scripts/p009_summary.py
```

Before stopping that isolated API, dot-source `demo_env.ps1` and run `scripts/p009_readback.py --database <the exact database printed or selected at startup>` with the project Python executable. The script rejects default and non-test database names.
