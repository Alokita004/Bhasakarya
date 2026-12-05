import { expect, it, vi } from 'vitest'
import { acceptsPlayback, stopPlayback } from '../hooks/voicePlayback'

it('clears every source and suppresses packets from repeatedly interrupted generations', () => {
  const audible = { stop:vi.fn(), disconnect:vi.fn(), onended:vi.fn() }
  const queued = { stop:vi.fn(), disconnect:vi.fn(), onended:vi.fn() }
  const state = { generation:1, suppressAudio:false, nextPlayback:4,
    playing:new Set([audible,queued] as unknown as AudioBufferSourceNode[]) }
  expect(acceptsPlayback(state,1)).toBe(true)
  for (const generation of [1,2]) {
    state.suppressAudio = true
    stopPlayback(state)
    expect(acceptsPlayback(state,generation)).toBe(false)
    state.generation++
    state.suppressAudio = false
    expect(acceptsPlayback(state,generation)).toBe(false)
    expect(acceptsPlayback(state,state.generation)).toBe(true)
  }
  for (const source of [audible,queued]) {
    expect(source.stop).toHaveBeenCalledOnce()
    expect(source.disconnect).toHaveBeenCalledOnce()
    expect(source.onended).toBeNull()
  }
  expect(state.playing.size).toBe(0)
  expect(state.nextPlayback).toBe(0)
})
