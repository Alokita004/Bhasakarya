# P008.1 Gemini Live connectivity report

**Verdict: CONDITIONALLY READY.** After the key was saved on 2026-12-03, the Developer API accepted the credential and opened a `gemini-4-live` session. Native audio, input and output transcription, and a blocking read-only function call were verified. An overlapping-speech interruption and comparative Hindi/Hinglish checks remain open.

## Local setup and model selection

- FastAPI reads the repository-root `.env` and gives process variables precedence. The probe uses the same secret location. Git ignores `.env`, and the file is untracked. The saved key had zero exact matches in the checked Git-visible files and built frontend assets.
- The existing Python 3.11 `.venv` has `google-genai==2.8.0` alongside the existing Pydantic and HTTPX pins. `pip check`, SDK inspection and authenticated Developer API interoperability passed.
- The default Python regression suite reported 45 passed and 18 emulator cases skipped, with one pre-existing AnyIO deprecation warning. These checks did not require application data writes.
- The default candidate is `gemini-4-live`, using the Developer API `v1beta`. Override it with `GEMINI_MODEL` in the root `.env`, a process variable, or `--model`. Google documents bidirectional streaming, native PCM audio, voice activity detection, interruption, input/output transcription, synchronous function calls in the default mode, and Hindi and English language support. Hinglish code-switching requires a practical audio test. [Live API overview](https://aistudio.google.com/docs/live-api) · [Capabilities and audio formats](https://aistudio.google.com/docs/live-api/capabilities) · [Live tools](https://aistudio.google.com/docs/live-api/tools)
- The test function returns a synthetic C-07 result with a randomized two-word phrase. The probe validates the tool name, exact arguments and call ID, then checks that Gemini uses the returned phrase. This fixture keeps operational records out of the developer API request.

## Capability verification

| Capability | Status | Evidence |
| --- | --- | --- |
| Credential file is Git-ignored and untracked | TESTED | `git check-ignore`; empty output from `git ls-files -- .env`. |
| SDK installation and imports | TESTED | SDK 2.8.0 installed. Existing backend pins preserved. |
| API authentication and key validity | TESTED | Authenticated model metadata returned in 311 ms. |
| Model accessibility and smoke-test quota | TESTED | `gemini-4-live` accepted setup and both successful smoke tests. No quota or billing errors were returned. Account-level limits and billing tier were not verified. |
| Live session setup and clean shutdown | TESTED | Setup acknowledged in 1,069 ms. Connection, audio and corrected function-call probes closed cleanly. |
| Native audio input | TESTED | Uploaded a 3.505-second 16 kHz mono PCM16 English speech sample. Input transcription contained the expected speech marker. |
| Native audio output | TESTED | Returned 1.96 seconds of non-silent 24 kHz mono PCM16, saved as `.tools/gemini-live-output.wav`. |
| Function calling and use of tool result | TESTED | Gemini called the expected function with `asset_code=C-07`, received the correlated read-only result, and spoke the verification phrase in a completed reply. |
| Input and output transcription | TESTED | Both streams returned text in the native audio test. |
| Voice activity and interruption | NOT VERIFIED | Automatic voice activity detection is used by the audio probe. A real overlapping-speech interruption exercise remains pending. |
| Hindi, English and Hinglish | NOT VERIFIED | English smoke test passed. Native comparative Hindi and Hinglish checks remain pending. |
| Observed latency | TESTED | Audio session connected in 662 ms. First returned audio was read 181 ms after starting the end-of-input signal. The successful tool session connected in 625 ms and completed its reply 3,529 ms after tool result submission. These are single-run client observations. |

## Run history

The first run exited 2 before connecting because the saved key field was empty. After the key was saved, connection and audio passed. The initial function probe received valid arguments but did not verify that the response incorporated its result. Gemini 4 Live defaults to asynchronous tool calls. Setting the read-only declaration to `BLOCKING` let the rerun verify the spoken result. The tool path only used synthetic data. [Google's Live tool behavior](https://aistudio.google.com/docs/live-api/tools#async-function-calling)

## Reproduce from the repository root

Save `GEMINI_API_KEY` in the ignored root `.env`. Keep FastAPI in its existing local mock mode. The standalone scripts select the Developer API directly and use one short session per invocation. The metadata lookup and successful Live handshake are reported separately. Exit 0 means the probe passed, 1 means a probe failed, and 2 means credentials were unavailable.

```powershell
& ./.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
& ./.venv/Scripts/python.exe scripts/test_gemini_connection.py
& ./.venv/Scripts/python.exe scripts/test_gemini_live_audio.py --expect-heard ready
& ./.venv/Scripts/python.exe scripts/test_gemini_function_calling.py
```

The generated input is `.tools/gemini-live-input.wav`. Supply another short, non-sensitive 16 kHz mono PCM16 WAV with `--wav`. Use `--output` to select a new file on repeat runs. The default response path is `.tools/gemini-live-output.wav`. Sending audio and performing a tool call consumes the configured project's existing quota. The probe never changes billing settings or deploys services. [Developer API pricing](https://aistudio.google.com/docs/pricing#gemini-4-live)

P008.2 verified the same model through the application’s enterprise tool registry, real Firebase identity and isolated Firestore fixtures. See the [P008.2 implementation report](P008_2_IMPLEMENTATION_REPORT.md#real-gemini-and-firebase-evidence) for actual calls and outcomes.

P008.3 exercised the actual browser-to-Gemini-to-Web-Audio path with a synthetic microphone source. See the [native audio report](P008_3_VOICE_REPORT.md#verification-and-limits) for the observed browser and provider evidence.
