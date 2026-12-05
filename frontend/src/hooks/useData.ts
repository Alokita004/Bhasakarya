import { useEffect, useState } from 'react'

export type Load<T> = { data?: T; error?: Error; loading: boolean }

export function useData<T>(loader: (signal: AbortSignal) => Promise<T>, revision = 0, enabled = true): Load<T> {
  const [state, set] = useState<{ loader: typeof loader; revision: number; value: Load<T> }>()
  useEffect(() => {
    if (!enabled) return
    const controller = new AbortController()
    loader(controller.signal).then(
      data => { if (!controller.signal.aborted) set({ loader, revision, value: { data, loading: false } }) },
      error => { if (!controller.signal.aborted) set({ loader, revision, value: { error, loading: false } }) },
    )
    return () => controller.abort()
  }, [loader, revision, enabled])
  if (!enabled) return { loading: false }
  if (state?.loader === loader && state.revision === revision) return state.value
  return { loading: true }
}
