import { describe, expect, it } from 'vitest'
import { VoiceActivity } from '../hooks/voiceActivity'

function motorFrame(amplitude: number, speech = 0) {
  let energy = 0
  for (let sample = 0; sample < 320; sample++) {
    const t = sample / 16000
    const value = amplitude * (Math.sin(2 * Math.PI * 50 * t) + 0.25 * Math.sin(2 * Math.PI * 200 * t))
      + speech * Math.sin(2 * Math.PI * 650 * t)
    energy += value ** 2
  }
  return Math.sqrt(energy / 320)
}

describe('voice activity over synthetic motor frames', () => {
  it.each([0, 0.01, 0.025, 0.06])('ignores steady motor amplitude %s and detects an isolated strong signal', motor => {
    const gate = new VoiceActivity()
    const noise = motorFrame(motor)
    for (let frame = 0; frame < 50; frame++) gate.observeQuiet(noise)
    for (let frame = 0; frame < 50; frame++) expect(gate.detect(noise, frame * 20)).toBeUndefined()
    const signal = motorFrame(motor, 0.20)
    for (let frame = 0; frame < 4; frame++) expect(gate.detect(signal, 1000 + frame * 20)).toBeUndefined()
    expect(gate.detect(signal,1080)).toBe(1000)
  })

  it('resets on silence and ignores short transients', () => {
    const gate = new VoiceActivity()
    for (let index = 0; index < 4; index++) expect(gate.detect(0.2,index*20)).toBeUndefined()
    expect(gate.detect(0.001,80)).toBeUndefined()
    expect(gate.detect(0.3,100)).toBeUndefined()
  })

  it('reports a sustained voice-like background burst as a possible interruption', () => {
    const gate = new VoiceActivity()
    const envelopes = [0.03,0.05,0.09,0.06,0.04]
    const detections = envelopes.map((level,index) => gate.detect(motorFrame(0.01,level*1.5),index*20))
    expect(detections).toEqual([undefined,undefined,undefined,undefined,0])
  })
})
