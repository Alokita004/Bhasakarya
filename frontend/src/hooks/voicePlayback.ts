type PlaybackState = {
  generation: number
  suppressAudio: boolean
  playing: Set<AudioBufferSourceNode>
  nextPlayback: number
}

export function stopPlayback(state: PlaybackState) {
  for (const source of state.playing) {
    source.onended = null
    source.stop()
    source.disconnect()
  }
  state.playing.clear()
  state.nextPlayback = 0
}

export function acceptsPlayback(state: PlaybackState, generation: number) {
  return state.generation === generation && !state.suppressAudio
}
