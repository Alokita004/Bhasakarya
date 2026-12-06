import { ArrowUpRight, BookOpen, Boxes, ClipboardList, Eye, EyeOff, Mic2, ShieldCheck } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { Brand, ThemeSwitch } from '../components/layout/Shell'
import { Badge, Button, ErrorBox, Loading } from '../components/common/ui'
import { useSession } from '../providers/session'
import { config } from '../services/config'

const accounts = [
  ['Technician', 'emp-001@bhashakarya.example'],
  ['Supervisor', 'emp-004@bhashakarya.example'],
  ['Administrator', 'emp-005@bhashakarya.example'],
] as const

export function Login() {
  const session = useSession()
  const location = useLocation()
  const next = typeof location.state?.from === 'string' && /^\/(?!\/)/.test(location.state.from) && location.state.from !== '/login' ? location.state.from : '/overview'
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [visible, setVisible] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  if (session.profile) return <Navigate to={next} replace />

  async function login(event: FormEvent) {
    event.preventDefault()
    setError('')
    setBusy(true)
    try { await session.login(email, password) } catch (failure) {
      const code = typeof failure === 'object' && failure !== null && 'code' in failure ? failure.code : ''
      setError(code === 'auth/network-request-failed' ? 'The authentication service could not be reached.' :
        'Sign-in failed. Check your demo email and password.')
    } finally { setBusy(false); setPassword('') }
  }

  return <main className="login">
    <section className="login-story" aria-label="About BhashaKarya">
      <div className="login-brand"><Brand /><Badge>{config.mode === 'local' ? 'Local demo' : 'Cloud demo'}</Badge></div>
      <div className="story-copy"><h1>Speak in your language.<br /><span>Turn knowledge into action.</span></h1>
        <p>Maintenance knowledge, warehouse inventory and authorized operations in one workspace.</p>
        <div className="story-card">
          <div className="story-card-title"><Mic2 size={19} /> Bhasha Live <span>Operations workspace</span></div>
          <div><BookOpen size={17} /> Retrieve equipment guidance and source documents.</div>
          <div><Boxes size={17} /> Check verified stock across authorized warehouses.</div>
          <div><ClipboardList size={17} /> Confirm business requests and review their receipts.</div>
        </div>
        <div className="story-links"><span><Mic2 size={18} /> Voice workspace</span><span><BookOpen size={18} /> Knowledge</span>
          <span><Boxes size={18} /> Inventory</span><span><ShieldCheck size={18} /> Approvals</span></div>
      </div>
      <small className="muted">Bhasha Manufacturing Pvt. Ltd. · Synthetic demo environment</small>
    </section>
    <section className="login-side">
      <div className="login-controls"><ThemeSwitch /><Badge>Demo environment</Badge></div>
      <div className="login-form-wrap">
        <div className="login-icon"><ShieldCheck size={22} /></div>
        <h2>Welcome back</h2><p>Sign in to your BhashaKarya workspace.</p>
        {session.loading && <Loading text="Verifying your session…" />}
        {session.error && <ErrorBox error={session.error} retry={session.retry} />}
        {error && <ErrorBox error={error} />}
        <div className="account-picks"><span>Demo accounts</span><div>{accounts.map(([role, account]) =>
          <Button key={role} variant="secondary" onClick={() => setEmail(account)} type="button">{role}</Button>)}</div></div>
        <form className="form-stack" onSubmit={login}>
          <label>Work email<input type="email" autoComplete="username" required value={email} onChange={event => setEmail(event.target.value)} placeholder="emp-001@bhashakarya.example" /></label>
          <label>Password<span className="password-field"><input type={visible ? 'text' : 'password'} autoComplete="current-password" required value={password} onChange={event => setPassword(event.target.value)} />
            <Button variant="ghost" aria-label={visible ? 'Hide password' : 'Show password'} onClick={() => setVisible(!visible)}>{visible ? <EyeOff size={18} /> : <Eye size={18} />}</Button></span></label>
          <Button type="submit" variant="gradient" disabled={busy || session.loading}>{busy ? 'Signing in…' : 'Sign in to workspace'} <ArrowUpRight size={17} /></Button>
        </form>
        <Button className="sso" disabled>Google Workspace SSO unavailable</Button>
        <small className="muted">{config.mode === 'local' ? 'Use the local demo password from your development setup.' :
          'Use the credentials provided for your demo account.'} Role and plant are verified after sign-in.</small>
      </div>
    </section>
  </main>
}
