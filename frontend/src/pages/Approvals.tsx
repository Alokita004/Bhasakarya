import { ShieldCheck, ClipboardCheck } from 'lucide-react'
import { useCallback, useRef, useState, type FormEvent } from 'react'
import { Activity } from '../components/common/Activity'
import { ActionAcknowledgement } from '../components/common/ActionAcknowledgement'
import { actionTitle, ReceiptCard, valueText } from '../components/common/Actions'
import { Badge, Button, date, Drawer, Empty, ErrorBox, Facts, Heading, idText, label, LoadView, Panel, Status } from '../components/common/ui'
import { useData } from '../hooks/useData'
import { useWorkspace } from '../providers/workspace'
import { usePreferences } from '../providers/preferences'
import { api, type Action } from '../services/api'

export function Approvals() {
  const { profile,plant,revision,refresh } = useWorkspace()
  const [selected, setSelected] = useState<Action>()
  const access = profile.role === 'supervisor'
  const queue = useData(useCallback(signal => api.approvals(plant,signal),[plant]),revision,access)
  if (!access) return <div className="page"><Heading title="Supervisor Approvals" /><ErrorBox error="This queue requires a verified supervisor account." /></div>
  return <div className="page">
    <Heading title="Supervisor Approvals & Authorization Queue"
      subtitle="Review the exact confirmed request details and record your decision." />
    <LoadView load={queue} retry={refresh}>{rows => <>
      <div className="metrics">
        <div className="metric warn"><div>Awaiting approval<ShieldCheck size={20} /></div><strong>{rows.length}</strong><small>Scoped requests</small></div>
        <div className="metric"><div>Stock transfers</div><strong>{rows.filter(row => row.kind === 'stock_transfer').length}</strong><small>Pending review</small></div>
        <div className="metric"><div>Procurement</div><strong>{rows.filter(row => row.kind === 'procurement').length}</strong><small>Pending review</small></div>
      </div>
      <div className="split-grid"><Panel title="Pending authorizations" action={<Badge>{rows.length} requests</Badge>}>
        {!rows.length ? <Empty>No requests currently await your review.</Empty> :
          <div className="request-list">{rows.map(row => <button key={row.id} className="request-item" onClick={() => setSelected(row)}>
            <span className="quick-icon"><ClipboardCheck size={20} /></span><span><strong>{actionTitle[row.kind]}</strong>
              <small className="mono">{idText(row.id)} · {row.owner_uid}</small><span className="muted small">Review by {date(row.expires_at)}</span></span>
            <Status value={row.status} />
          </button>)}</div>}
      </Panel><Panel title="Authorization details"><Empty>Select a confirmed request to view its parameters, requester and audit events.</Empty></Panel></div>
    </>}</LoadView>
    {selected && <Drawer title={actionTitle[selected.kind]+' sign-off'} description="Review the request and record a scoped approval decision." onClose={() => setSelected(undefined)}>
      <ReviewPanel key={selected.id} action={selected} onUpdate={next => { setSelected(next); refresh() }} />
    </Drawer>}
  </div>
}

function ReviewPanel({ action, onUpdate }: { action: Action; onUpdate(action: Action): void }) {
  const { plant,revision,refresh } = useWorkspace()
  const { language } = usePreferences()
  const [reason, setReason] = useState('')
  const [decision,setDecision] = useState<'approve' | 'reject'>()
  const [error,setError] = useState<Error>()
  const [busy,setBusy] = useState(false)
  const lock = useRef(false)
  const retryKey = useRef<{ signature: string; key: string } | null>(null)
  const audit = useData(useCallback(signal => api.audit(plant,action.id,signal),[plant,action.id]),revision)
  async function submit(event: FormEvent) {
    event.preventDefault()
    if (!decision || !reason.trim() || lock.current) return
    lock.current = true
    const signature = decision+':'+reason.trim()
    if (retryKey.current?.signature !== signature) retryKey.current = { signature,key:crypto.randomUUID() }
    setError(undefined)
    setBusy(true)
    try { onUpdate(await api.review(action,decision,reason.trim(),retryKey.current.key)); setDecision(undefined) }
    catch (failure) {
      setError(failure as Error)
      try { onUpdate(await api.action(action.id)) } catch { /* Keep the original failure visible. */ }
    } finally { lock.current = false; setBusy(false) }
  }
  return <div className="section-stack">
    <Status value={action.status} />
    <Facts entries={[[ 'Action ID',<span className="mono break">{action.id}</span> ],['Requester',action.owner_uid],['Expires',date(action.expires_at)],
      ...Object.entries(action.payload).map(([key,value]): [string,string] => [label(key),valueText(value)])]} />
    {error && <ErrorBox error={error} />}
    {action.status === 'awaiting_approval' && <form className="form-stack" onSubmit={submit}>
      <label>Review comment<textarea required maxLength={500} rows={3} value={reason} onChange={event => setReason(event.target.value)} /></label>
      <div className="button-row"><Button variant="primary" disabled={busy} aria-pressed={decision === 'approve'} onClick={() => setDecision('approve')}>Approve</Button>
        <Button disabled={busy} aria-pressed={decision === 'reject'} onClick={() => setDecision('reject')}>Reject</Button></div>
      {decision && <Button type="submit" variant="gradient" disabled={busy || !reason.trim()}>{busy ? 'Submitting…' : `Confirm ${decision === 'approve' ? 'approval' : 'rejection'}`}</Button>}
    </form>}
    {action.receipt && <ReceiptCard receipt={action.receipt} />}
    <ActionAcknowledgement key={`${action.id}-${action.status}-${language}`} action={action}
      locale={language === 'English' ? 'en-IN' : language === 'हिंदी' ? 'hi-IN' : 'hinglish'} />
    <Panel title="Audit activity"><LoadView load={audit} retry={refresh}>{rows => <Activity events={rows.items} />}</LoadView></Panel>
  </div>
}
