/* Local microphone meter. Only level values leave the worklet. */
class BhashaLevelMeter extends AudioWorkletProcessor {
  frames = 0
  process(inputs) {
    const samples = inputs[0]?.[0]
    if (!samples?.length || ++this.frames % 12 !== 0) return true
    let sum = 0
    for (const sample of samples) sum += sample * sample
    this.port.postMessage(Math.sqrt(sum / samples.length))
    return true
  }
}
registerProcessor('bhasha-level-meter', BhashaLevelMeter)
