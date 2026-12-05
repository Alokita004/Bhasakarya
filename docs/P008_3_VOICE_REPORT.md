# P008.3 native audio integration

Bhasha Live uses **push-to-talk** with the existing equipment selector. A browser AudioWorklet converts microphone samples to mono 16 kHz PCM16 LE in 20 ms chunks. An authenticated FastAPI WebSocket forwards them to `gemini-4-live` and streams 24 kHz PCM16 back to Web Audio playback. The frontend displays Gemini's input and output transcriptions alongside independently verified business results. Google documents the PCM formats and manual activity boundaries used here. [Gemini Live capabilities](https://aistudio.google.com/docs/live-api/capabilities)

## Start the actual voice application

Start the seeded Auth and Firestore emulators using the [Windows integration guide](FRONTEND_INTEGRATION_GUIDE.md). Start FastAPI in a repository-root PowerShell terminal with the server-only key saved in the ignored `.env`. Use the existing backend port after stopping an older instance you started on that port.

```powershell
. ./scripts/demo_env.ps1
$env:AGENT_PROVIDER = 'gemini_live'
$env:FRONTEND_ORIGINS = 'http://127.0.0.1:5173,http://localhost:5173'
& ./.venv/Scripts/python.exe -m backend.app
```

In a separate terminal, run `npm --prefix frontend run dev`. Open [BhashaKarya](http://localhost:5173), sign in as Technician, and open **Bhasha Live**. Select **C-07**, click the microphone to **Start native voice**, and speak once the page shows **Listening**. Click **Finish speaking** to hear the reply. Try “Please look up the equipment details for conveyor C zero seven. Say its equipment code.” Use **Interrupt reply** or **Disconnect voice** to stop playback. Typed lookup remains available.

The Gemini provider is explicit opt-in. Spoken demo input is sent to Google. Leave **Allow one proposal** off for a read-only session. An opt-in can create one pending action through the existing dispatcher. The visible authenticated confirmation and supervisor review controls retain execution authority.

## Implementation and boundaries

| Component | Behavior |
| --- | --- |
| Capture | AudioWorklet converts browser sample rates, averages channels, reports level and transfers 640-byte PCM chunks. |
| Transport | Exact browser Origin plus Firebase-authenticated, 30-second single-use ticket. The gateway verifies session, context and expiry. Per-user socket exclusivity and frame, recording, output and lifetime limits bound use. |
| Provider | One Gemini Live session per spoken turn over the same browser socket. Manual activity start/end delimit push-to-talk. The existing blocking tool registry reads authorized synthetic evidence and may prepare a draft only after explicit opt-in. |
| Authorization | Active input places a compare-and-set confirmation guard in `voice_sessions`. Completion, interruption or disconnect releases that turn's guard. Correction advances the context revision and rejects stale tools and confirmations. |
| Playback | Audio buffers play in sequence. Explicit interruption stops queued playback and suppresses remaining audio for that generation. |
| Data | The app keeps raw audio and transcripts ephemeral. The actual Gemini key stays server-side. Ticket storage is process-local for the single local worker. |

## Verification and limits

- Real Edge native-audio scenario passed with a synthetic microphone WAV. The browser's live recording reached Gemini, the input transcript matched the equipment request, the real equipment tool emitted `equipment_identified`, the spoken transcript returned C-07, and a non-silent 24 kHz buffer started in the browser's actual Web Audio output graph. This exercised the app pipeline without a physical microphone or speakers. The first run passed in 51.3 seconds including service startup; the browser scenario itself ran in 27.5 seconds.
- The same real browser scenario passed after frame-limit and playback-stop hardening. The scenario ran in 30.5 seconds, and the whole invocation took 57.6 seconds. These are test elapsed times.
- The backend wire tests use a controlled provider double to isolate ticket, frame, guard and transition behavior. They cover denied Origin, ticket replay, sequence validation, explicit stop and guard release, and an authenticated owner confirmation producing a persisted receipt after audio ends. These tests are separate from the real Gemini browser run.
- Full Python emulator regression returned 69 passed and 2 opt-in Gemini cases skipped. The default Edge run returned 7 passed and 2 opt-in Gemini cases skipped. Frontend lint, type checking, production build and four component tests passed.
- The final isolated gateway rerun passed on both the in-memory and emulator stores. The opt-in real Gemini text-agent browser regression also passed after sharing the provider setup with native voice.
- Default Firestore read-back retained 958 records across 18 fixture collections. The real key was absent from generated JavaScript and OpenAPI in the exact-match scan.
- Hands-free listening, automatic acoustic barge-in and comparative Hindi/Hinglish speech quality remain pending. Push-to-talk and explicit stop are the verified operating modes. No acoustic latency or physical-device success claim is made.

For the opt-in real browser check, use a short synthetic 16 kHz mono PCM16 WAV containing the sample sentence and approximately three seconds of leading silence. From `frontend/` with the emulators running:

```powershell
$env:AGENT_PROVIDER = 'gemini_live'
$env:NO_PROXY = '127.0.0.1,localhost'
$env:BK_VOICE_WAV = (Resolve-Path ../.tools/p008-3-browser.wav).Path
& ./node_modules/.bin/playwright.cmd test --grep 'native audio streams'
```

The WAV and the browser's generated results are local and ignored. The test runner uses a separate seeded Firestore database. [Wire contract](API_CONTRACT.md#real-time-voice)
