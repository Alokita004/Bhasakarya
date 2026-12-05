import { useCallback, useEffect, useRef, useState } from 'react'
import { api, type Action } from '../../services/api'
import { Button, ErrorBox } from './ui'

export function ActionAcknowledgement({ action, locale, auto, blocked }: {
  action: Action; locale: 'en-IN' | 'hi-IN' | 'hinglish'; auto?: boolean; blocked?: boolean;
}) {
  const audio = useRef<HTMLAudioElement>(null)
  const active = useRef<AbortController | undefined>(undefined)
  const objectUrl = useRef<string | undefined>(undefined)
  const [url,setUrl] = useState<string>()
  const [error,setError] = useState<Error>()
  const [loading,setLoading] = useState(false)
  const id = action.id
  const status = action.status
  const eligible = Boolean(action.workflow && ['succeeded','awaiting_approval','cancelled','rejected','expired','invalidated'].includes(status))

  const release = useCallback(() => {
    active.current?.abort()
    active.current = undefined
    audio.current?.pause()
    if (objectUrl.current) URL.revokeObjectURL(objectUrl.current)
    objectUrl.current = undefined
  },[])

  const request = useCallback(async () => {
    if (!eligible || active.current) return
    const controller = new AbortController()
    active.current = controller
    setError(undefined)
    setLoading(true)
    try {
      const result = await api.actionAcknowledgement(id,locale,controller.signal)
      if (controller.signal.aborted) return
      objectUrl.current = URL.createObjectURL(result)
      setUrl(objectUrl.current)
    } catch (failure) {
      if (!controller.signal.aborted) setError(failure as Error)
    } finally {
      if (active.current === controller) { active.current = undefined; setLoading(false) }
    }
  },[eligible,id,locale])

  useEffect(() => {
    const timer = auto ? window.setTimeout(() => void request(), 0) : undefined
    return () => { window.clearTimeout(timer); release() }
  },[auto,request,release,status])

  useEffect(() => {
    if (!url || !audio.current) return
    if (blocked) audio.current.pause()
    else if (!audio.current.ended && audio.current.currentTime === 0) void audio.current.play().catch(() => undefined)
  },[url,blocked])

  if (!eligible) return null
  return <div className="section-stack">
    {url ? <audio ref={audio} src={url} controls aria-label="Gemini status acknowledgement" /> :
      <Button disabled={loading || blocked} onClick={() => void request()}>{loading ? 'Generating spoken status…' : 'Hear status'}</Button>}
    {error && <ErrorBox error={error} />}
  </div>
}
