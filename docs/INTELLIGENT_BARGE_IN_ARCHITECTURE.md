# Intelligent barge-in architecture

Enable **Interrupt by speaking** in Bhasha Live to retain the microphone during playback. The AudioWorklet continues to emit 20 ms PCM frames. The browser’s adaptive energy gate detects sustained activity, stops and disconnects every scheduled source, suppresses the old generation, and keeps enough pre-roll to include the beginning of the new utterance. Only the new input-ready generation consumes that buffer.

The authenticated WebSocket validates `input.barge` against the active generation. It signals `ActivityStart` to Gemini when the old upstream response is active and observes `server_content.interrupted` when supplied. It has a bounded wait and starts a fresh upstream audio turn on the same application conversation. The app conversation retains employee, plant and verified current context. Tool definitions and previous draft facts are provided explicitly to the fresh upstream turn. [Gemini Live API reference](https://aistudio.google.com/api-reference/live) · [Google Live capability guide](https://aistudio.google.com/docs/live-api/capabilities)

Only a scoped follow-up voice turn exposes the correction tool. It validates the transcribed correction, current input guard, business context and authorized plant. Context and obsolete draft updates share one transaction. A result from an obsolete revision cannot authorize a new draft. A prior completed transaction retains its receipt. The browser continues to require the explicit confirmation control.

The same playback engine handles ordinary and interrupted audio. The suite distinguishes synthetic microphone tests, provider-level events and physical acoustic behavior. [Streaming protocol](VOICE_STREAMING_PROTOCOL.md)
