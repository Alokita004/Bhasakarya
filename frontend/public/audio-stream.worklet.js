/* Average across input sample boundaries, then emit transferable PCM16 LE frames. */
class BhashaPcmCapture extends AudioWorkletProcessor {
  ratio = sampleRate / 16000
  remaining = this.ratio
  sum = 0
  frames = 0
  power = 0
  buffer = new ArrayBuffer(640)
  view = new DataView(this.buffer)

  process(inputs) {
    const channels = inputs[0]
    if (!channels?.length) return true
    for (let index = 0; index < channels[0].length; index++) {
      let value = 0
      for (const channel of channels) value += channel[index] / channels.length
      let width = 1
      while (width > 1e-8) {
        const used = Math.min(width, this.remaining)
        this.sum += value * used
        this.remaining -= used
        width -= used
        if (this.remaining > 1e-8) continue
        const sample = Math.max(-1, Math.min(1, this.sum / this.ratio))
        this.view.setInt16(this.frames * 2, Math.round(sample * (sample < 0 ? 32768 : 32767)), true)
        this.power += sample * sample
        this.remaining = this.ratio
        this.sum = 0
        if (++this.frames === 320) {
          this.port.postMessage({ pcm:this.buffer, level:Math.sqrt(this.power / 320) }, [this.buffer])
          this.buffer = new ArrayBuffer(640)
          this.view = new DataView(this.buffer)
          this.frames = 0
          this.power = 0
        }
      }
    }
    return true
  }
}

registerProcessor('bhasha-pcm-capture', BhashaPcmCapture)
