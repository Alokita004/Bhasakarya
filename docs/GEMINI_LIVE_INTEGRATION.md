# Gemini Live integration

The local backend reads the key from its private configuration and uses the configured Live model. The browser receives neither the key nor the upstream connection. The installed SDK exposes `ActivityStart`, `ActivityEnd`, `ActivityHandling.START_OF_ACTIVITY_INTERRUPTS`, `LiveServerContent.interrupted` and `LiveServerToolCallCancellation.ids`. The application’s generation and revision checks also apply when Gemini emits no cancellation message. [Live API reference](https://aistudio.google.com/api-reference/live)

Use the [connectivity report](GEMINI_CONNECTIVITY_REPORT.md) for P008.1 capabilities, [native voice report](P008_3_VOICE_REPORT.md) for the existing browser pipeline, and [interruption test report](BARGE_IN_TEST_REPORT.md) for the selected model’s observed P008.5 behavior.
