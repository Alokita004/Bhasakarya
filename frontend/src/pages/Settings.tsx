import { LogOut, Mic2, ShieldCheck, SlidersHorizontal } from 'lucide-react'
import { useEffect, useState } from 'react'
import { ThemeSwitch } from '../components/layout/Shell'
import { Badge, Button, ErrorBox, Facts, Heading, label, Panel, plantLabel } from '../components/common/ui'
import { useData } from '../hooks/useData'
import { usePreferences } from '../providers/preferences'
import { useSession } from '../providers/session'
import { useWorkspace } from '../providers/workspace'
import { api } from '../services/api'
import { config } from '../services/config'

export function Settings() {
  const { profile } = useWorkspace()
  const { logout } = useSession()
  const preferences = usePreferences()
  const agent = useData(api.agentConfig,0)
  const [devices,setDevices] = useState<MediaDeviceInfo[]>([])
  const [error,setError] = useState('')
  useEffect(() => {
    let current = true
    const update = () => {
      navigator.mediaDevices?.enumerateDevices().then(items => {
        if (current) setDevices(items.filter(item => item.kind === 'audioinput' && item.deviceId))
      }).catch(() => { if (current) setDevices([]) })
    }
    update()
    navigator.mediaDevices?.addEventListener('devicechange',update)
    return () => { current = false; navigator.mediaDevices?.removeEventListener('devicechange',update) }
  }, [])
  return <div className="page">
    <Heading title="Settings" subtitle="Manage device preferences and view your verified employee access." />
    <div className="split-grid">
      <Panel title="Employee profile" action={<ShieldCheck size={20} />}>
        <Facts entries={[[ 'Name',profile.display_name ],['Employee UID',profile.uid],['Role',label(profile.role)],['Plants',profile.plant_ids.map(plantLabel).join(', ')]]} />
        <Button onClick={() => void logout().catch(() => setError('Sign-out failed. Please try again.'))}><LogOut size={17} /> Sign out</Button>
        {error && <ErrorBox error={error} />}
      </Panel>
      <Panel title="Preferences" action={<SlidersHorizontal size={20} />}>
        <div className="form-stack"><div className="theme-line"><span>Theme</span><ThemeSwitch /></div>
          <label>Preferred language<select value={preferences.language} onChange={event => preferences.setLanguage(event.target.value as typeof preferences.language)}>
            <option>English</option><option>हिंदी</option><option>Hinglish</option>
          </select></label>
          <label>Microphone<select value={devices.some(device => device.deviceId === preferences.device) ? preferences.device : ''}
            onChange={event => preferences.setDevice(event.target.value)}><option value="">Browser default</option>
            {devices.map((device,index) => <option key={device.deviceId} value={device.deviceId}>{device.label || `Microphone ${index+1}`}</option>)}
          </select></label>
          <label className="check-row"><input type="checkbox" checked={preferences.noise} onChange={event => preferences.setNoise(event.target.checked)} /> Noise suppression and echo cancellation</label>
        </div>
      </Panel>
      <Panel title="Environment" action={<Badge>{config.mode === 'local' ? 'Local Demo Mode' : 'Cloud Demo Mode'}</Badge>}>
        <Facts entries={[[ 'Firebase project',config.firebase.projectId ],['Backend',config.backend],
          ['Agent',agent.data?.provider === 'gemini_live' ? 'Gemini Live' : agent.data ? 'Mock' : 'Unavailable']]} />
      </Panel>
      <Panel title="Audio" action={<Mic2 size={18} />}><p className="muted">{agent.data?.voice_enabled
        ? 'Push-to-talk with Gemini Live is available in Bhasha Live.' : 'Microphone level preview is available in Bhasha Live. Native audio requires the Gemini provider.'}</p></Panel>
    </div>
  </div>
}
