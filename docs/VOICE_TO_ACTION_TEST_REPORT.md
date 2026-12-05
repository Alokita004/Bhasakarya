# P008.4 voice-to-action test report

2026-12-03 · Windows, Edge, local Firebase emulators and Gemini Developer API

## Results

| Layer | Observed result |
| --- | --- |
| Python unit, controlled provider, backend emulator and local infrastructure | 71 passed and eight opt-in real-provider parametrizations skipped in the final combined run. |
| Frontend static and component checks | ESLint, TypeScript, Vite production build and all four Vitest tests passed. |
| Default Edge browser | Six cases passed in the default run and three real-Gemini cases were skipped by design. The outage case exposed two identical status alerts. After sharing the snapshot error boundary, its targeted rerun passed. |
| Live Edge work order | One passed in 1.6 minutes including startup. A synthetic microphone streamed English speech to Gemini, which invoked the scoped tools and prepared the C-07 work order. The test checked sources, confirmed the draft, received an actual acknowledgement WAV and followed the same receipt record from Overview. |
| Live material requests | The initial run passed all three real-speech cases in 128.55 seconds. Firestore persisted a C-07/SP-002 reservation, a WH-B-01 to WH-A-01 transfer for C-07/SP-001, and a P-02/SP-004 procurement request. The last two required a supervisor. The technician review was rejected, and approval returned the actual persisted identifier. |
| Live material acknowledgements | The expanded run passed reservation and procurement with real PCM WAVs, matching persisted records and workflow events. Transfer passed queued-state speech and approval, then the transcript guard rejected one committed response. The targeted rerun after adding one bounded synthesis retry passed in 66.46 seconds. It verified both transfer acknowledgements, the persisted receipt and workflow events. |
| Normal startup and default data | Vite, Swagger, health and readiness each returned HTTP 200. Read-back matched 958 default records across 18 fixture collections. The configured key was absent from generated JavaScript and OpenAPI in an exact-match scan. |
| Physical microphone and speaker | Pending manual verification. |

The controlled tests cover actual equipment and knowledge retrieval from seeded fixtures, validated inventory recommendations and approved alternatives, explicit confirmation, authorization, approval and rejection, cancellation and expiry, stale context, concurrent reservation, retries, database and provider failure, activity, receipts and dashboard data. The default browser regression separately exercises page rendering and refresh with the local API and Firebase emulators. Browser synthetic input verifies software capture, while actual audibility on a physical device is a manual check.

## Reproduction

Start the Firebase fallback from the [workflow guide](VOICE_TO_ACTION_WORKFLOWS.md#windows-startup). Run from the repository root with the ignored local password file:

```powershell
. ./scripts/demo_env.ps1
$env:BHASHA_DEMO_PASSWORD = (Get-Content .tools/demo-password.txt -Raw).Trim()
$env:BHASHA_RUN_BACKEND_EMULATOR_TESTS = '1'
$env:BHASHA_RUN_EMULATOR_TESTS = '1'
$env:NO_PROXY = '127.0.0.1,localhost'
& ./.venv/Scripts/python.exe -m pytest -q --tb=short
Remove-Item Env:BHASHA_RUN_BACKEND_EMULATOR_TESTS
Remove-Item Env:BHASHA_RUN_EMULATOR_TESTS
npm --prefix frontend run lint
npm --prefix frontend test
npm --prefix frontend run build
npm --prefix frontend run e2e
```

For the live material run, prepare 16 kHz mono PCM16 speech WAVs under the ignored `.tools/` directory. The three input cases are `p008-4-reserve.wav` (request a reservation of two SP-002 for C-07 at WH-A-01), `p008-4-transfer.wav` (request a transfer of one SP-001 for C-07 into WH-A-01), and `p008-4-procure.wav` (request procurement of two SP-004 for P-02 at WH-A-01 with a maintenance reason). Explicitly ask to prepare the request for button confirmation. The test requires a configured backend-only key and isolated seeded fixtures.

```powershell
$env:BHASHA_RUN_BACKEND_EMULATOR_TESTS = '1'
$env:BHASHA_RUN_VOICE_ACTION_TESTS = '1'
& ./.venv/Scripts/python.exe -m pytest -q --tb=short -s backend/tests/test_backend.py -k 'real_voice_material_workflows and firestore'
```

To reproduce the Edge work-order run, use a 16 kHz mono PCM16 WAV with roughly three seconds of leading silence followed by “C-07 has a conveyor overheating alarm. Check the SOP and prepare a routine inspection work order.” Save it as `.tools/p008-4-browser-order.wav` and run from `frontend/`:

```powershell
$env:AGENT_PROVIDER = 'gemini_live'
$env:NO_PROXY = '127.0.0.1,localhost'
$env:BK_VOICE_WORKFLOW = 'order'
$env:BK_VOICE_CAPTURE_MS = '16500'
$env:BK_VOICE_WAV = (Resolve-Path ../.tools/p008-4-browser-order.wav).Path
& ./node_modules/.bin/playwright.cmd test --grep 'real voice work order confirms'
```

## Manual device verification

Start the isolated demo described in the [workflow guide](VOICE_TO_ACTION_WORKFLOWS.md#windows-startup). In Edge or Chrome, allow the physical microphone, select C-07 and begin native voice. Enable one proposal, speak the work-order scenario, finish the turn, inspect source links and click **Confirm request**. Listen for the committed outcome, open its linked record and compare its ID with the receipt, then reopen Overview and find the same ID. Repeat the material scenarios with the appropriate equipment and sign in as Supervisor to approve or reject pending transfer and procurement requests. Capture the locale, device, environment, action status, receipt linkage and audible result. Repeat with Hindi and Hinglish to assess speech recognition, transcript verification and pronunciation. This physical microphone and speaker procedure remains pending.
