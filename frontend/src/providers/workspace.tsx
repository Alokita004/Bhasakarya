import { createContext, useContext, useState, type ReactNode } from 'react'
import type { Profile } from '../services/api'

type Scope = { profile: Profile; plant: string; setPlant(plant: string): void; revision: number; refresh(): void }
const Context = createContext<Scope | null>(null)

export function WorkspaceProvider({ profile, children }: { profile: Profile; children: ReactNode }) {
  const [selected, setPlant] = useState(profile.plant_ids[0] ?? '')
  const [revision, setRevision] = useState(0)
  const plant = profile.plant_ids.includes(selected) ? selected : profile.plant_ids[0] ?? ''
  return <Context.Provider value={{ profile, plant, setPlant, revision, refresh: () => setRevision(n => n+1) }}>{children}</Context.Provider>
}

export function useWorkspace() {
  const value = useContext(Context)
  if (!value) throw new Error('Workspace provider missing')
  return value
}
