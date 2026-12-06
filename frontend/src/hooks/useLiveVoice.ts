import { useCallback, useEffect, useRef, useState } from 'react'
import { api, type Action, type AgentEvent, type Citation, type ContextProfile, type Decision, type Stock } from '../services/api'
import { config } from '../services/config'
import { auth } from '../services/firebase'
import { VoiceActivity } from './voiceActivity'
import { acceptsPlayback, stopPlayback } from './voicePlayback'

type Phase = 'off' | 'connecting' | 'listening' | 'processing' | 'speaking' | 'interrupting' | 'ready' | 'error'
type Locale = 'en-IN' | 'hi-IN' | 'hinglish'
export type VoiceTurn = {
  user: string; agent: string; status: string; citations: Citation[]; events: AgentEvent[];
  rows: Stock[]; decision?: Decision; action?: Action;
  context?: ContextProfile; interruption?: { playbackMs: number; onsetMs: number; providerMs?: number };
  requests?: { records: Array<{ record_id: string; kind: Action['kind']; status: string }>; requests: Array<{ id: string; kind: Action['kind']; status: string }> };
}
type Options = {
  context: ContextProfile; plant: string; locale: Locale; device: string; noise: boolean;
  allowProposal: boolean; acoustic: boolean; complete(turn: VoiceTurn): void;
  change(context: ContextProfile, invalidatedIds: string[]): void;
  proposed(action: Action): void;
}
type Capture = { stream: MediaStream; source?: MediaStreamAudioSourceNode; node?: AudioWorkletNode; mute?: GainNode }
type Connection = {
  context: AudioContext; scope: string; socket?: WebSocket; stopRequest: AbortController;
  capture?: Capture; phase: Phase; generation: number; seq: number; lastServerSeq: number; outputSeq: number;
  turn?: VoiceTurn; suppressAudio: boolean; complete: Options['complete']; playing: Set<AudioBufferSourceNode>; nextPlayback: number;
  profile: ContextProfile; change: Options['change']; acoustic: boolean; barge?: VoiceTurn['interruption'];
  proposed: Options['proposed'];
  buffered: Array<{ pcm: ArrayBuffer; level: number }>; activity: VoiceActivity; quiet: number; automatic: boolean;
  recordingTimer?: ReturnType<typeof setTimeout>; openingTimer?: ReturnType<typeof setTimeout>;
  drainTimer?: ReturnType<typeof setTimeout>;
}
const empty = (): VoiceTurn => ({ user:'',agent:'',status:'',citations:[],events:[],rows:[] })

function send(connection: Connection, type: string, payload = {}) {
  const socket = connection.socket
  if (!socket || socket.readyState !== WebSocket.OPEN || socket.bufferedAmount > 128 * 1024) {
    throw new Error('Voice transport is unavailable or congested. Reconnect to try again.')
  }
  socket.send(JSON.stringify({ v:1,type,id:crypto.randomUUID(),payload }))
}

function stopCapture(connection: Connection) {
  clearTimeout(connection.recordingTimer)
  clearTimeout(connection.drainTimer)
  connection.drainTimer = undefined
  connection.buffered = []
  const capture = connection.capture
  connection.capture = undefined
  capture?.node?.port.close()
  capture?.source?.disconnect()
  capture?.node?.disconnect()
  capture?.mute?.disconnect()
  capture?.stream.getTracks().forEach(track => track.stop())
}

function play(connection: Connection, pcm: string, drained: () => void) {
  const bytes = Uint8Array.from(atob(pcm), char => char.charCodeAt(0))
  if (!bytes.length || bytes.length % 2 || bytes.length > 12000) throw new Error('Invalid voice playback packet.')
  const { context } = connection
  if (connection.nextPlayback - context.currentTime > 12) throw new Error('Voice playback queue is full.')
  const buffer = context.createBuffer(1, bytes.length / 2, 24000)
  const output = buffer.getChannelData(0)
  const view = new DataView(bytes.buffer)
  for (let i = 0; i < output.length; i++) output[i] = view.getInt16(i * 2, true) / 32768
  const source = context.createBufferSource()
  source.buffer = buffer
  source.connect(context.destination)
  connection.playing.add(source)
  source.onended = () => {
    source.disconnect()
    connection.playing.delete(source)
    if (!connection.playing.size) drained()
  }
  const when = Math.max(connection.nextPlayback, context.currentTime + 0.025)
  source.start(when)
  connection.nextPlayback = when + buffer.duration
}

export function useLiveVoice() {
  const connection = useRef<Connection | null>(null)
  const [phase,setPhase] = useState<Phase>('off')
  const [level,setLevel] = useState(0)
  const [error,setError] = useState('')
  const [interruption,setInterruption] = useState<VoiceTurn['interruption']>()
  const [transcript,setTranscript] = useState({ user:'',agent:'' })

  const release = useCallback(() => {
    const active = connection.current
    connection.current = null
    if (!active) return
    active.stopRequest.abort()
    clearTimeout(active.openingTimer)
    stopCapture(active)
    stopPlayback(active)
    active.socket?.close()
    void active.context.close().catch(() => undefined)
  },[])
  useEffect(() => release,[release])

  const close = useCallback(() => { release(); setLevel(0); setPhase('off'); setError(''); setInterruption(undefined); setTranscript({ user:'',agent:'' }) },[release])
  const fail = (message: string) => { release(); setLevel(0); setError(message); setPhase('error') }

  function phaseFor(active: Connection, value: Phase) {
    active.phase = value
    if (connection.current === active) setPhase(value)
  }

  function finish() {
    const active = connection.current
    if (!active || active.phase !== 'listening') return
    if (!active.acoustic) stopCapture(active)
    clearTimeout(active.recordingTimer)
    clearTimeout(active.drainTimer)
    active.drainTimer = undefined
    active.buffered = []
    setLevel(0)
    phaseFor(active,'processing')
    try { send(active,'input.end') } catch (failure) { fail((failure as Error).message) }
  }

  async function start(options: Options) {
    const scope = `${options.context.session_id}/${options.locale}/${options.acoustic}`
    let active = connection.current
    if (active && active.phase !== 'ready') return
    if (!window.AudioContext || !navigator.mediaDevices?.getUserMedia) {
      fail('Voice capture is unavailable in this browser. You can continue by typing.'); return
    }
    setError('')
    setTranscript({ user:'',agent:'' })
    const reused = active?.scope === scope && active.socket?.readyState === WebSocket.OPEN
    if (!active || !reused) {
      release()
      try {
        active = { context:new AudioContext(), scope, stopRequest:new AbortController(), phase:'connecting',
          generation:0, seq:0, lastServerSeq:0, outputSeq:0, suppressAudio:false,
          complete:options.complete, playing:new Set(), nextPlayback:0, profile:options.context, change:options.change,
          acoustic:options.acoustic, buffered:[], activity:new VoiceActivity(), quiet:0, automatic:false, proposed:options.proposed }
      } catch { fail('Could not start audio playback. You can continue by typing.'); return }
      connection.current = active
    }
    const session = active
    session.complete = options.complete
    session.change = options.change
    session.proposed = options.proposed
    session.profile = options.context
    session.automatic = false
    session.barge = undefined
    session.buffered = []
    session.activity = new VoiceActivity()
    setInterruption(undefined)
    phaseFor(session,'connecting')
    session.seq = 0
    session.turn = empty()
    try {
      await session.context.resume()
      if (!reused) await session.context.audioWorklet.addModule('/audio-stream.worklet.js')
      if (connection.current !== session) return
      if (!session.capture) {
        const stream = await navigator.mediaDevices.getUserMedia({ audio:{ channelCount:1,
          echoCancellation:options.noise || options.acoustic, noiseSuppression:options.noise, ...(options.device ? { deviceId:{ exact:options.device } } : {}) } })
        if (connection.current !== session) { stream.getTracks().forEach(track => track.stop()); return }
        const capture: Capture = { stream }
        session.capture = capture
        stream.getAudioTracks().forEach(track => track.addEventListener('ended',() => {
          if (connection.current === session && session.capture === capture) fail('The microphone disconnected. Reconnect or continue by typing.')
        },{ once:true }))
      }
      if (reused) { send(session,'input.start',{ allow_proposal:options.allowProposal }); return }

      const ticket = await api.voiceTicket({ session_id:options.context.session_id, plant_id:options.plant,
        context_version:options.context.context_version },session.stopRequest.signal)
      const idToken = config.mode === 'cloud' ? await auth.currentUser?.getIdToken() : undefined
      if (config.mode === 'cloud' && !idToken) throw new Error('Sign in again before beginning voice.')
      if (connection.current !== session) return
      const endpoint = new URL('/api/v1/ws/voice',config.backend)
      endpoint.protocol = endpoint.protocol === 'https:' ? 'wss:' : 'ws:'
      const socket = new WebSocket(endpoint)
      session.socket = socket
      session.openingTimer = setTimeout(() => {
        if (connection.current === session) fail('Voice connection timed out. Reconnect or continue by typing.')
      },15000)
      socket.onopen = () => {
        try { send(session,'session.start',{ ticket:ticket.ticket, id_token:idToken, locale:options.locale,
          mode:options.acoustic ? 'barge_in' : 'push_to_talk' }) }
        catch (failure) { fail((failure as Error).message) }
      }
      socket.onclose = event => {
        if (connection.current !== session) return
        if (event.code === 1000 && !session.turn) return
        fail('Voice disconnected. Reconnect or continue by typing.')
      }
      socket.onerror = () => {
        if (connection.current === session) fail('Could not connect to native voice. You can continue by typing.')
      }
      socket.onmessage = ({ data }) => {
        if (connection.current !== session) return
        try {
          const frame = JSON.parse(data)
          if (frame.v !== 1 || frame.seq !== session.lastServerSeq + 1) throw new Error('Voice messages were out of sequence.')
          session.lastServerSeq = frame.seq
          const body = frame.payload
          if (frame.type === 'error') throw new Error(body.message || 'Native voice is unavailable.')
          if (frame.type === 'session.ready') {
            send(session,'input.start',{ allow_proposal:options.allowProposal })
            return
          }
          if (frame.type === 'provider.interrupted' && session.barge && body.generation === session.generation) {
            session.barge.providerMs = body.elapsed_ms
            setInterruption({ ...session.barge })
            return
          }
          if (frame.type === 'context.updated' && body.generation === session.generation &&
              body.context_version === session.profile.context_version+1) {
            session.profile = body.context
            session.change(session.profile,body.context.invalidated_ids)
            return
          }
          if (body.context_version !== session.profile.context_version) return
          if (frame.type === 'input.ready' && body.generation > session.generation &&
              (session.phase === 'connecting' || session.phase === 'interrupting')) {
            clearTimeout(session.openingTimer)
            session.generation = body.generation
            session.outputSeq = 0
            session.suppressAudio = false
            const current = session.capture
            if (!current) return
            if (!current.node) {
              current.source = session.context.createMediaStreamSource(current.stream)
              current.node = new AudioWorkletNode(session.context,'bhasha-pcm-capture')
              current.mute = session.context.createGain()
              current.mute.gain.value = 0
              current.source.connect(current.node).connect(current.mute).connect(session.context.destination)
              current.node.port.onmessage = ({ data }) => {
                if (connection.current !== session || session.capture !== current) return
                try { captureFrame(session,data) } catch (failure) { fail((failure as Error).message) }
              }
            }
            phaseFor(session,'listening')
            session.seq = 0
            drainBuffered(session)
            session.recordingTimer = setTimeout(finish,59000)
            return
          }
          const turn = session.turn
          if (!turn || body.generation !== session.generation) return
          if (session.phase === 'interrupting') return
          switch (frame.type) {
            case 'transcript.partial':
            case 'transcript.final': {
              const speaker = body.speaker === 'user' ? 'user' : 'agent'
              turn[speaker] = (turn[speaker] + body.text).slice(0,8000)
              setTranscript({ user:turn.user,agent:turn.agent })
              break
            }
            case 'audio.out':
              if (body.chunk_seq !== session.outputSeq++) throw new Error('Voice audio packets were out of sequence.')
              if (!acceptsPlayback(session,body.generation)) break
              phaseFor(session,'speaking')
              play(session,body.pcm_b64,() => {
                if (!session.turn) { if (session.acoustic) stopCapture(session); phaseFor(session,'ready') }
              })
              break
            case 'playback.stop': session.suppressAudio = true; stopPlayback(session); break
            case 'knowledge.citations': turn.citations = body.citations; break
            case 'agent.activity': turn.events = body.events; break
            case 'inventory.snapshot': turn.rows = body.rows; turn.decision = body.decision; break
            case 'requests.status': turn.requests = body.result; break
            case 'action.updated':
              turn.action = body.action
              if (session.acoustic) session.proposed(body.action)
              break
            case 'turn.completed':
              if (!session.acoustic) stopCapture(session)
              clearTimeout(session.recordingTimer)
              turn.status = body.status
              turn.context = session.profile
              turn.interruption = session.barge
              session.complete(turn)
              session.turn = undefined
              setTranscript({ user:'',agent:'' })
              setLevel(0)
              if (!session.playing.size) {
                if (session.acoustic) stopCapture(session)
                phaseFor(session,'ready')
              }
              break
          }
        } catch (failure) { fail((failure as Error).message) }
      }
    } catch (failure) {
      if (connection.current === session) fail(failure instanceof DOMException && failure.name === 'NotAllowedError' ?
        'Microphone permission was denied. You can continue by typing.' : 'Could not start native voice. Check your microphone or continue by typing.')
    }
  }

  function sendAudio(session: Connection, chunk: Connection['buffered'][number]) {
    send(session,'audio.in',{ chunk_seq:session.seq++,pcm_b64:btoa(String.fromCharCode(...new Uint8Array(chunk.pcm))) })
    setLevel(Math.min(1,chunk.level*4))
    if (session.automatic) {
      session.quiet = session.activity.speech(chunk.level) ? 0 : session.quiet+1
      if (session.quiet >= 80) finish()
    }
  }

  function drainBuffered(session: Connection) {
    session.drainTimer = undefined
    if (connection.current !== session || session.phase !== 'listening') return
    try {
      for (let sent = 0; sent < 2 && session.buffered.length && session.socket &&
           session.socket.bufferedAmount < 64 * 1024; sent++) {
        sendAudio(session,session.buffered.shift()!)
      }
      if (session.buffered.length) session.drainTimer = setTimeout(() => drainBuffered(session),20)
    } catch (failure) { fail((failure as Error).message) }
  }

  function captureFrame(session: Connection, chunk: { pcm: ArrayBuffer; level: number }) {
    if (session.phase === 'interrupting' || session.drainTimer) {
      if (session.buffered.length >= 750) throw new Error('Interruption took too long. Reconnect to continue.')
      session.buffered.push(chunk)
    } else if (session.phase === 'listening') {
      sendAudio(session,chunk)
    } else if (session.acoustic && session.phase === 'speaking' && session.playing.size) {
      session.buffered.push(chunk)
      if (session.buffered.length > 30) session.buffered.shift()
      const detected = performance.now()
      const onset = session.activity.detect(chunk.level,detected)
      if (onset !== undefined) {
        session.suppressAudio = true
        stopPlayback(session)
        const playbackMs = Math.round(performance.now()-detected)
        const onsetMs = Math.round(performance.now()-onset)
        session.barge = { playbackMs,onsetMs }
        setInterruption(session.barge)
        session.automatic = true
        session.quiet = 0
        session.turn = empty()
        setTranscript({ user:'',agent:'' })
        phaseFor(session,'interrupting')
        session.openingTimer = setTimeout(() => {
          if (connection.current === session && session.phase === 'interrupting') fail('The correction turn could not open. Reconnect to continue.')
        },15000)
        const prefix = session.buffered.slice(-5).flatMap(frame => Array.from(new Uint8Array(frame.pcm)))
        send(session,'input.barge',{ generation:session.generation,playback_stop_ms:playbackMs,
          speech_onset_stop_ms:onsetMs,pre_roll_b64:btoa(String.fromCharCode(...prefix)) })
      }
    } else if (session.acoustic && session.phase === 'processing') {
      session.activity.observeQuiet(chunk.level)
    }
  }

  function interrupt() {
    const active = connection.current
    if (!active) return
    active.suppressAudio = true
    stopPlayback(active)
    if (!active.turn) { phaseFor(active,'ready'); return }
    stopCapture(active)
    setLevel(0)
    phaseFor(active,'processing')
    try { send(active,'input.interrupt') } catch (failure) { fail((failure as Error).message) }
  }

  return { phase,level,error,transcript,interruption,start,finish,close,interrupt }
}
