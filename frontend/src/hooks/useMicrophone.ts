import { useCallback, useEffect, useRef, useState } from 'react'

type Capture = { state: 'off' | 'connecting' | 'listening' | 'error'; level: number; message?: string }
type Resource = { stream?: MediaStream; context?: AudioContext; node?: AudioWorkletNode; frame?: number }

export function useMicrophone(device: string, noise: boolean) {
  const [capture,setCapture] = useState<Capture>({ state:'off',level:0 })
  const resource = useRef<Resource | null>(null)

  const release = useCallback(() => {
    const active = resource.current
    resource.current = null
    if (active?.frame !== undefined) cancelAnimationFrame(active.frame)
    active?.node?.disconnect()
    active?.node?.port.close()
    active?.stream?.getTracks().forEach(track => track.stop())
    if (active?.context && active.context.state !== 'closed') void active.context.close().catch(() => undefined)
  }, [])

  const stop = useCallback(() => { release(); setCapture({ state:'off',level:0 }) },[release])
  useEffect(() => release,[release])

  async function start() {
    if (resource.current) return
    if (!navigator.mediaDevices?.getUserMedia || !window.AudioContext) {
      setCapture({ state:'error',level:0,message:'Microphone capture is unavailable in this browser.' }); return
    }
    const active: Resource = {}
    resource.current = active
    setCapture({ state:'connecting',level:0 })
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: {
        ...(device ? { deviceId:{ exact:device } } : {}), noiseSuppression:noise, echoCancellation:noise,
      } })
      if (resource.current !== active) { stream.getTracks().forEach(track => track.stop()); return }
      active.stream = stream
      stream.getAudioTracks().forEach(track => track.addEventListener('ended',stop,{ once:true }))
      const context = new AudioContext()
      active.context = context
      await context.resume()
      if (resource.current !== active) return
      const input = context.createMediaStreamSource(stream)
      const update = (level: number) => {
        if (resource.current === active) setCapture({ state:'listening',level:Math.min(1,Math.max(0,level*4)) })
      }
      try {
        await context.audioWorklet.addModule('/audio-meter.worklet.js')
        if (resource.current !== active) return
        active.node = new AudioWorkletNode(context,'bhasha-level-meter')
        active.node.port.onmessage = event => { if (typeof event.data === 'number') update(event.data) }
        const muted = context.createGain()
        muted.gain.value = 0
        input.connect(active.node).connect(muted).connect(context.destination)
      } catch {
        if (resource.current !== active) return
        const analyser = context.createAnalyser()
        const samples = new Float32Array(analyser.fftSize)
        input.connect(analyser)
        const measure = () => {
          if (resource.current !== active) return
          analyser.getFloatTimeDomainData(samples)
          update(Math.sqrt(samples.reduce((sum,sample) => sum + sample*sample,0)/samples.length))
          active.frame = requestAnimationFrame(measure)
        }
        active.frame = requestAnimationFrame(measure)
      }
      update(0)
    } catch (failure) {
      if (resource.current !== active) return
      release()
      setCapture({ state:'error',level:0,message: failure instanceof DOMException && failure.name === 'NotAllowedError' ?
        'Microphone permission was denied. You can continue by typing.' : 'Could not start the microphone. Check the selected device or use text.' })
    }
  }
  return { ...capture,start,stop }
}
