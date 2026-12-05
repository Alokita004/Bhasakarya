/** A short energy gate over 20 ms frames. Room noise and speech can overlap. */
export class VoiceActivity {
  private floor = 0.006
  private frames = 0
  private onset = 0

  observeQuiet(level: number) {
    this.floor = Math.min(0.08, this.floor * 0.92 + level * 0.08)
  }

  speech(level: number) {
    return level >= Math.max(0.022, this.floor * 2.7)
  }

  detect(level: number, now: number) {
    if (!this.speech(level)) {
      this.frames = 0
      this.observeQuiet(level)
      return undefined
    }
    if (this.frames++ === 0) this.onset = now
    if (this.frames < 5) return undefined
    this.frames = 0
    return this.onset
  }
}
