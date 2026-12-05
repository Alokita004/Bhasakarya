# Voice performance measurements

The browser uses `performance.now()` for the interval from the first qualifying activity frame through scheduled audio cancellation, and for the interval from the detector decision to issuing stop commands. This includes the detector’s consecutive-frame window. The browser does not observe the acoustic output of the physical speaker.

FastAPI measures its wait for the provider interruption event separately. Input-ended to context update and input-ended to recommendation use server monotonic time. Invalidation and context update share one transaction, so there is no separate inter-commit interval. The workflow duration uses persisted backend timestamps. Confirmation-to-durable-commit attribution requires a further timing trace.

Engineering targets are context invalidation within 500 ms after validation, recommendation within five seconds, and provider-event-to-playback-stop within 200 ms where the provider event drives playback. Client acoustic gating normally stops playback before a provider event reaches the browser. [Measured evidence](BARGE_IN_TEST_REPORT.md)

The isolated gateway sample reached corrected context in 391 ms and a recommendation in 1,250 ms after input end. The two context writes occurred in the same commit. The confirmation API returned the committed receipt in 94 ms. The Edge digital microphone test measured 80 ms from the first qualifying frame to issuing playback stop. Separate automatic-VAD overlap tests observed provider signals after 437 ms and 408 ms. Physical audible-stop latency remains unmeasured.

The temperature-sensor transfer variant measured 157 ms to the corrected context, 2,094 ms to the corrected recommendation, and 78 ms for confirmation to return the committed replacement receipt.
