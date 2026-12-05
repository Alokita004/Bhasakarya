# P009 performance benchmark

The phase keeps independent timing domains. The gateway evaluator uses its client monotonic clock for authenticated ticket and WebSocket initialization, input end to first reply audio, and the overall draft task. FastAPI uses its own monotonic clock for upstream initialization, including the provider slot wait, and each dispatcher call. Context and action invalidation share a transaction. Browser input-frame latency is measured in the browser. The provider probe uses its own elapsed clock. No cross-process timestamps are subtracted.

The machine-readable [performance CSV](../evaluation-results/p009/performance.csv) contains minimum, median, mean, nearest-rank P95, maximum and sample count. Missing values are excluded from latency distributions. A failed task stays in the corresponding task denominator. These latency samples include local test resource contention, specific synthesized utterances and the configured upstream provider.

The historical P008.5 80 ms browser observation remains a point measurement. P009 observed 80 ms again in the synthetic Edge scenario. Acoustic output stop latency remains unmeasured. The provider probe measures its actual interruption signal and tool cancellation separately. [Raw model events](../evaluation-results/p009/provider-auto.json) · [Tool event order](../evaluation-results/p009/provider-tool.json)

| Monotonic interval | n | Minimum ms | Median ms | Mean ms | P95 ms | Maximum ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ticket through authenticated WebSocket ready | 35 | 15 | 46 | 64.71 | 94 | 703 |
| Initial Gemini slot wait and session open | 35 | 1,063 | 1,703 | 1,970.60 | 4,094 | 4,687 |
| Input end to first gateway audio | 35 | 94 | 844 | 1,148.66 | 3,344 | 3,422 |
| One dispatcher invocation | 60 | 0 | 39.5 | 80.02 | 250 | 625 |
| Corrected input end to revised context | 8 | 125 | 164 | 183.62 | 297 | 297 |
| Entire gateway task through observed terminal state | 35 | 16,516 | 32,578 | 32,234.86 | 45,406 | 49,704 |

For the standalone auto-VAD probe, the model emitted interruption 371.83 ms after overlap started. It completed the old turn 46.56 ms later. The bounded tool probe emitted the matching cancellation 504.92 ms after overlap, followed by interruption and turn completion. Additional audio arrived on the same provider connection after the cancelled tool path. Browser and provider times measure separate conditions.

A second automatic-VAD run observed interruption after 405.74 ms. It delivered zero additional audio messages before the old turn completed and then produced new audio on the same connection. [Repeated probe](../evaluation-results/p009/provider-auto-repeat.json)

The corrected temperature-sensor Gateway scenario measured 125 ms to context update, 2,750 ms to corrected recommendation and 78 ms from confirmation submission through the response with the persisted receipt. These are individual samples. [Confirmed trial](../evaluation-results/p009/browser-and-transaction.json)
