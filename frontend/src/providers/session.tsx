import { onAuthStateChanged, signInWithEmailAndPassword, signOut } from 'firebase/auth'
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { ApiError, api, type Profile } from '../services/api'
import { auth } from '../services/firebase'

type State = { profile?: Profile; loading: boolean; error?: string }
type Session = State & { login(email: string, password: string): Promise<void>; logout(): Promise<void>; retry(): void }
const SessionContext = createContext<Session | null>(null)

export function SessionProvider({ children }: { children: ReactNode }) {
  const [state, set] = useState<State>({ loading: true })
  const [revision, setRevision] = useState(0)
  useEffect(() => {
    let controller: AbortController | undefined
    const unsubscribe = onAuthStateChanged(auth, user => {
      controller?.abort()
      if (!user) { set({ loading: false }); return }
      const request = new AbortController()
      controller = request
      set({ loading: true })
      api.profile(request.signal).then(profile => {
        if (!request.signal.aborted) set({ profile, loading: false })
      }, error => {
        if (!request.signal.aborted) set({ loading: false, error: error instanceof ApiError ? error.message : 'Employee verification failed.' })
      })
    })
    return () => { controller?.abort(); unsubscribe() }
  }, [revision])
  const login = async (email: string, password: string) => { await signInWithEmailAndPassword(auth, email.trim(), password) }
  return <SessionContext.Provider value={{ ...state, login, logout: () => signOut(auth), retry: () => setRevision(n => n+1) }}>
    {children}
  </SessionContext.Provider>
}

export function useSession() {
  const value = useContext(SessionContext)
  if (!value) throw new Error('Session provider missing')
  return value
}
