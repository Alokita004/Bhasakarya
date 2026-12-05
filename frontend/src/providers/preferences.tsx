import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'

export type Theme = 'dark' | 'light'
export type Language = 'English' | 'हिंदी' | 'Hinglish'
type Preferences = {
  theme: Theme; setTheme(theme: Theme): void
  language: Language; setLanguage(language: Language): void
  device: string; setDevice(device: string): void
  noise: boolean; setNoise(noise: boolean): void
}
const Context = createContext<Preferences | null>(null)

export function PreferencesProvider({ children }: { children: ReactNode }) {
  const [theme, setTheme] = useState<Theme>(() => localStorage.getItem('bk.theme') === 'light' ? 'light' : 'dark')
  const [language, setLanguage] = useState<Language>(() => {
    const saved = localStorage.getItem('bk.language')
    return saved === 'English' || saved === 'हिंदी' ? saved : 'Hinglish'
  })
  const [device, setDevice] = useState(() => localStorage.getItem('bk.device') ?? '')
  const [noise, setNoise] = useState(() => localStorage.getItem('bk.noise') !== 'false')
  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('bk.theme', theme)
    localStorage.setItem('bk.language', language)
    localStorage.setItem('bk.device', device)
    localStorage.setItem('bk.noise', String(noise))
  }, [theme, language, device, noise])
  return <Context.Provider value={{ theme, setTheme, language, setLanguage, device, setDevice, noise, setNoise }}>{children}</Context.Provider>
}

export function usePreferences() {
  const value = useContext(Context)
  if (!value) throw new Error('Preferences provider missing')
  return value
}
