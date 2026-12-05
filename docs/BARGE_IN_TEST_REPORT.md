# P008.5 interruption test report

2026-12-03 · Windows, isolated Firebase emulator records, configured Gemini Developer API

The mandatory scenarios below use the seeded technician, C-07 and C-08 equipment, and a temporary named database. The old C-07 request uses SP-002. The corrected C-08 request uses SP-006 at WH-A-01. The fixture lists five SP-006 units at that destination before operational reservations. The reserved quantity in the correction scenario is two. 

| Case | Input and expected result | Evidence |
| --- | --- | --- |
| TC-01 | Ordinary finished voice turn plays a reply and releases the input guard | Controlled WebSocket regression and P008.4 live baseline |
| TC-02 | Speech while playing stops the old reply | Live gateway exercised `input.barge` with synthetic English speech. See the live browser and provider results below. |
| TC-03 | “C-08, not C-07” advances revision and changes equipment | Live Gemini and Firestore. Revision 0 → 1, old action invalidated and replaced. |
| TC-04 | One → two updates the draft | Live C-08 correction and controlled transaction assert quantity two. P008.4 also covers quantity-only correction through REST. |
| TC-05 | “Cancel the request” retires a current draft | Controlled dispatcher and emulator pass. Simultaneous live audio cancellation remains unverified. |
| TC-06 | Clarification preserves current draft | Controlled dispatcher preserves the draft on a C-08 question. |
| TC-07 | Old Confirm returns stale and writes nothing | Controlled and live Firestore pass. |
| TC-08 | Previous inventory result finishes after correction | Delayed worker released after revision changes. Controlled dispatcher discards it as stale. |
| TC-09 | Old PCM cannot restart interrupted playback | Focused playback test clears audible and queued sources and rejects old generations. Browser network fault injection remains pending. |
| TC-10 | Repeated interruptions use new generations | Focused playback test fences two successive removed generations. Repeated acoustic interruptions remain unverified. |
| TC-11 | Disconnect while correcting releases owned turn | Ordinary gateway cleanup exercised. Exact correction-time network fault remains unverified. |
| TC-12 | Reconnect retains corrected context | Owner-scoped current-context read and revision filtering exercised in controlled tests. Browser disconnection and reconnection during a correction remains pending. |
| TC-13 | Duplicate confirm returns the same receipt | Controlled and Firestore pass with no duplicate reservation. |
| TC-14 | Concurrent confirmation cannot bypass correction | Controlled live-guard check plus concurrent confirm and correction on the in-memory and Firestore stores. The persisted state matched the actual winning operation. |
| TC-15 | Request to move to unauthorized Plant C is denied | In-memory and Firestore scope denial. Cross-employee context access also denied. |
| TC-16 | Noise alone cannot start an operational transaction | Synthetic steady motor frames did not open the detector after calibration. A strong voice-like envelope triggered the energy gate. Authenticated confirmation remains required. Human speech over industrial noise remains unverified. |
| TC-17 | English correction is recognized | Real synthetic English speech drove a committed C-08/SP-006 reservation. |
| TC-18 | Hindi interruption | Pending manual verification. |
| TC-19 | Hinglish interruption | Pending manual verification. |
| TC-20 | WOW reflects completed corrected workflow | Controlled and live gateway tests match the actual reservation receipt to Overview data. |

## Live gateway evidence

The opt-in run passed in 94.44 seconds. The previous action `act-aa1f3811764e85fcd29cc1011e275626` was invalidated without a reservation. The fresh receipt was `record-act-57327c533d57a9196d0795c0a514be5a` for C-08, SP-006, WH-A-01, quantity two. The audit and Overview tests checked the same action. Gemini supplied the acknowledgement WAV.

The temperature-sensor variant passed in 71.87 seconds after normalizing the spoken SP001 and WHA-01 aliases. It invalidated the C-07/SP-001 stock-transfer proposal `act-17a7d16867243ac45c4019862170efde` and verified there was no transfer record for it. The fresh C-08/SP-006 reservation receipt was `record-act-8ea01b84e4ef7fd178e3cfbdc003493f`. Input end to revised context was 157 ms, input end to recommendation was 2,094 ms, and confirmation returned the committed receipt in 78 ms.

The measured intervals were 391 ms from input end to confirmed context update, 1,250 ms from input end to the recommendation, and 94 ms from confirmation submission to the response containing the committed record. This run used socket-injected synthetic PCM and has no browser or physical audio-stop latency. With manual activity signaling, the gateway did not receive a provider `interrupted` event in this run. The browser generation fence and bounded upstream turnover are independent of that notification.

In two separate tool-free Gemini automatic-VAD overlap probes, the configured `gemini-4-live` model emitted `interrupted` 437 ms and 408 ms after the synthetic input feeder started. This measures provider detection and signaling in that configuration. Browser playback timing and manual activity signaling are separate.

## Live Edge evidence

The opt-in browser scenario passed in 1.5 minutes including service startup. Edge recorded digital browser microphone input through the real AudioWorklet and live gateway. The browser stopped its old playback queue, moved to generation 2 and preserved the complete correction. The audited previous action `act-6bde1855e9b3ebc45d0fba9a2eb0cf4a` became invalidated. The test confirmed the replacement in Bhasha Live, viewed the receipt, expanded the real Overview timeline and opened the matching SP-006 business record.

The browser measured 80 ms from the first qualifying activity frame to issuing playback-stop commands, with less than one millisecond between its detector decision and issuing those commands at millisecond resolution. This synthetic digital test does not measure audible output from a physical speaker. Earlier attempts exposed a correction buffering limit and clipped input. The bounded queue, paced upload and longer end-of-speech window resolved those cases.

The standard Edge run passed seven scenarios and skipped four opt-in cases. The separate P008.4 live work-order browser regression passed in 1.1 minutes, including real acknowledgement playback and Overview refresh. The generated JavaScript and public OpenAPI did not contain the configured key in the exact-match scan. Read-back matched all 958 default fixture records.

## Reproduction

Start the Auth and Firestore emulators described in the [local demo](HACKATHON_DEMO_GUIDE.md). From the repository root:

```powershell
. ./scripts/demo_env.ps1
$env:BHASHA_DEMO_PASSWORD = (Get-Content .tools/demo-password.txt -Raw).Trim()
$env:BHASHA_RUN_EMULATOR_TESTS = '1'
$env:BHASHA_RUN_BACKEND_EMULATOR_TESTS = '1'
$env:NO_PROXY = '127.0.0.1,localhost'
& ./.venv/Scripts/python.exe -m pytest -q --tb=short
npm --prefix frontend test
npm --prefix frontend run lint
npm --prefix frontend run build
```

Synthesize the two [demonstration utterances](HACKATHON_DEMO_GUIDE.md#p0085-local-demonstration) to mono 16 kHz PCM16 WAV files. Name the files `.tools/p008-5-initial.wav` and `.tools/p008-5-correction.wav`. The initial WAV should ask for a detailed spoken explanation, giving room to interrupt. The existing private Gemini key must be present.

```powershell
$env:BHASHA_RUN_BARGE_TEST = '1'
& ./.venv/Scripts/python.exe -m pytest -q -s --tb=short backend/tests/test_backend.py -k 'real_gemini_barge_correction and firestore'
& ./.venv/Scripts/python.exe ./scripts/test_gemini_barge_in.py
```

For the sensor variant, prepare `.tools/p008-5-sensor.wav` with “Prepare a stock transfer request for conveyor C-07. Transfer one temperature sensor, part SP-001, into local warehouse WH-A-01. Check stock and prepare the transfer now. I will confirm with the button.” Set `$env:BHASHA_BARGE_SENSOR = '1'` before the opt-in Python scenario and reuse the C-08 correction WAV.

Run the automated browser version from `frontend/`:

```powershell
$env:AGENT_PROVIDER = 'gemini_live'
$env:BK_BARGE_LIVE = '1'
$env:NO_PROXY = '127.0.0.1,localhost'
& ./node_modules/.bin/playwright.cmd test --grep 'real barge-in corrects'
```

## Controlled noise and manual testing

Vitest exercised quiet and three increasing synthetic 50 Hz motor-hum amplitudes with a 200 Hz harmonic. The test calibrated the software noise floor and checked a 650 Hz surrogate activity signal. It also checked rejection of brief transients. These are normalized digital amplitudes, with no calibrated sound level or real speech/noise mixture.

To verify acoustically, use the [live demo](HACKATHON_DEMO_GUIDE.md) with a physical headset. Say the correction while hearing the first reply. Repeat in Hindi and Hinglish. Record detection, stops, recognition, stale-action status and the corrected receipt. Repeat in safe controlled noise with a measured stimulus and record false detections and misses separately. This manual test remains open.
