import { Check, ClipboardList, ShieldCheck } from 'lucide-react'
import { useRef, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { api, type Action, type CatalogPart, type ContextProfile, type Equipment, type Kind, type Proposal, type Receipt } from '../../services/api'
import { Badge, Button, date, ErrorBox, Facts, label, Panel, Status } from './ui'

export const actionTitle: Record<Kind, string> = {
  work_order: 'Work order', stock_reservation: 'Stock reservation', stock_transfer: 'Stock transfer', procurement: 'Procurement request',
}
const receiptPage: Record<Kind, string> = {
  work_order: '/work-orders', stock_reservation: '/inventory', stock_transfer: '/transfers', procurement: '/procurement',
}
export const businessRecordLink = (kind: Kind, id: string) => `${receiptPage[kind]}?record=${encodeURIComponent(id)}`
export function valueText(value: unknown): string {
  if (value === undefined || value === null) return '—'
  if (Array.isArray(value)) return value.map(item => {
    if (item && typeof item === 'object' && 'source_warehouse_id' in item && 'quantity' in item) {
      return `${item.source_warehouse_id}: ${item.quantity}`
    }
    return valueText(item)
  }).join(', ')
  if (typeof value === 'object') return Object.entries(value).map(([key, item]) => `${key}: ${valueText(item)}`).join(' · ')
  return String(value)
}

export function ReceiptCard({ receipt }: { receipt: Receipt }) {
  return <section className="receipt" aria-label="Execution receipt">
    <div className="receipt-title"><Check size={20} /><strong>Execution receipt</strong><Badge tone="good">Committed</Badge></div>
    <Facts entries={[['Record ID', <span className="mono break">{receipt.record_id}</span>],
      ['Record status', <Status value={receipt.record_status} />], ['Committed at', date(receipt.committed_at)],
      ['Origin', label(receipt.data_origin)]]} />
    <Link className="text-link" to={businessRecordLink(receipt.kind,receipt.record_id)}>Open business record</Link>
  </section>
}

export function ActionCard({ action, onChange, disabled = false }:
  { action: Action; onChange(action: Action): void; disabled?: boolean }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<Error>()
  const inFlight = useRef(false)
  const keys = useRef<Partial<Record<'confirm' | 'cancel', string>>>({})
  const effectiveStatus = ['proposed','awaiting_approval'].includes(action.status) &&
    new Date(action.expires_at).getTime() <= Date.now() ? 'expired' : action.status
  const editable = effectiveStatus === 'proposed' || effectiveStatus === 'awaiting_approval'

  async function run(kind: 'confirm' | 'cancel' | 'refresh') {
    if (inFlight.current) return
    inFlight.current = true
    setBusy(true)
    setError(undefined)
    try {
      if (kind === 'refresh') onChange(await api.action(action.id))
      else {
        const key = keys.current[kind] ??= crypto.randomUUID()
        onChange(await api[kind](action, key))
      }
    } catch (failure) {
      setError(failure as Error)
      if (kind !== 'refresh') {
        try { onChange(await api.action(action.id)) } catch { /* Original error remains visible. */ }
      }
    } finally { setBusy(false); inFlight.current = false }
  }

  return <Panel className="action-card" title={actionTitle[action.kind]} action={<Status value={effectiveStatus} />}>
    <p className="muted mono small break">Action {action.id}</p>
    <Facts entries={Object.entries(action.payload).map(([key, value]) => [label(key), valueText(value)])} />
    {action.workflow && <p className="small muted">Voice proposal · {action.workflow.documents.length} cited documents · {action.workflow.warehouses.length} warehouses checked</p>}
    <p className="action-approval"><ShieldCheck size={16} /> {action.approval_required ? 'Supervisor approval required after confirmation' : 'Your confirmation is required'}</p>
    {editable && <p className="muted small">Expires {date(action.expires_at)}</p>}
    {effectiveStatus === 'awaiting_approval' && <p role="status">Awaiting supervisor review.</p>}
    {effectiveStatus === 'invalidated' && <p role="status">Prepare a new proposal for the current context or stock.</p>}
    {error && <ErrorBox error={error} />}
    {!action.receipt && <div className="button-row">
      {effectiveStatus === 'proposed' && <Button variant="primary" disabled={busy || disabled} onClick={() => void run('confirm')}>Confirm request</Button>}
      {editable && <Button disabled={busy || disabled} onClick={() => void run('cancel')}>Cancel request</Button>}
      <Button variant="ghost" disabled={busy} onClick={() => void run('refresh')}>Refresh status</Button>
    </div>}
    {busy && <span role="status" className="small muted">Submitting…</span>}
    {action.receipt && <ReceiptCard receipt={action.receipt} />}
  </Panel>
}

export type DraftDefaults = { equipment?: string; part?: string; warehouse?: string; quantity?: number; primary?: string; issue?: string }

export function ProposalForm({ kind, plant, equipment, parts, warehouses, defaults = {}, context, onPrepared }:
  { kind: Kind; plant: string; equipment: Equipment[]; parts: CatalogPart[]; warehouses: Array<{ id: string; name: string }>;
    defaults?: DraftDefaults; context?: ContextProfile; onPrepared(action: Action): void }) {
  const [asset, setAsset] = useState(context?.equipment_id ?? defaults.equipment ?? '')
  const [part, setPart] = useState(defaults.part ?? '')
  const [warehouse, setWarehouse] = useState(defaults.warehouse ?? warehouses[0]?.id ?? '')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<Error>()
  const command = useRef<{ signature: string; key: string } | null>(null)
  const pending = useRef(false)
  const selectable = parts.filter(row => !asset || row.equipment_ids.includes(asset))
  const suppliers = parts.find(row => row.id === part)?.suppliers ?? []
  const isWork = kind === 'work_order'

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (pending.current) return
    const data = new FormData(event.currentTarget)
    const value = (name: string) => String(data.get(name) ?? '').trim()
    const payload: Proposal['payload'] = asset ? { equipment_id: asset } : {}
    if (isWork) {
      payload.issue = value('issue')
      payload.priority = value('priority')
      if (value('ticket')) payload.source_ticket_id = value('ticket')
    } else {
      payload[kind === 'stock_transfer' ? 'destination_warehouse_id' : 'warehouse_id'] = warehouse
      payload.part_id = part
      payload.quantity = Number(value('quantity'))
      if (kind === 'procurement') {
        payload.reason = value('reason')
        if (value('supplier')) payload.supplier_id = value('supplier')
      } else if (defaults.primary && part === defaults.part && asset === defaults.equipment) payload.primary_part_id = defaults.primary
      if (kind === 'stock_reservation' && value('workOrder')) payload.work_order_id = value('workOrder')
    }
    const body: Proposal = { kind, plant_id: plant, payload, ...(context ? {
      session_id: context.session_id, context_version: context.context_version,
    } : {}) }
    const signature = JSON.stringify(body)
    if (command.current?.signature !== signature) command.current = { signature, key: crypto.randomUUID() }
    pending.current = true
    setBusy(true)
    setError(undefined)
    try { onPrepared(await api.prepare(body, command.current.key)) }
    catch (failure) { setError(failure as Error) }
    finally { pending.current = false; setBusy(false) }
  }

  return <form className="form-stack" onSubmit={submit}>
    <fieldset disabled={busy} className="form-stack">
      <label>Equipment {context ? <input value={equipment.find(row => row.id === asset)?.asset_code ?? asset} readOnly /> :
        <select required={isWork} value={asset} onChange={event => { setAsset(event.target.value); setPart('') }}>
          <option value="">{isWork ? 'Select equipment' : 'Optional equipment'}</option>
          {equipment.map(row => <option key={row.id} value={row.id}>{row.asset_code} · {label(row.type)}</option>)}
        </select>}</label>
      {isWork ? <>
        <label>Issue<textarea name="issue" defaultValue={defaults.issue} required maxLength={500} rows={4} placeholder="Describe the fault or maintenance need" /></label>
        <label>Priority<select name="priority"><option value="routine">Routine</option><option value="high">High</option><option value="critical">Critical</option></select></label>
        <label>Source ticket ID (optional)<input name="ticket" pattern="[A-Za-z0-9][A-Za-z0-9_~\x2d]{0,199}" /></label>
      </> : <>
        <label>{kind === 'stock_transfer' ? 'Destination warehouse' : 'Warehouse'}<select required value={warehouse} onChange={event => setWarehouse(event.target.value)}>
          <option value="">Select warehouse</option>{warehouses.map(row => <option key={row.id} value={row.id}>{row.name}</option>)}
        </select></label>
        <label>Spare part<select required value={part} onChange={event => setPart(event.target.value)}>
          <option value="">Select part</option>{selectable.map(row => <option key={row.id} value={row.id}>{row.sku} · {row.name}</option>)}
        </select></label>
        <label>Requested quantity<input name="quantity" type="number" min={1} max={10000} step={1} defaultValue={defaults.quantity ?? 1} required /></label>
        {kind === 'procurement' && <>
          <label>Reason<textarea name="reason" required maxLength={500} rows={3} /></label>
          <label>Supplier (optional)<select key={part} name="supplier"><option value="">No supplier selected</option>
            {suppliers.map(row => <option key={row.id} value={row.id}>{row.name}</option>)}</select></label>
        </>}
        {kind === 'stock_reservation' && <label>Related work order ID (optional)<input name="workOrder" /></label>}
      </>}
      <Button variant="gradient" type="submit" disabled={busy}><ClipboardList size={17} /> {busy ? 'Preparing…' : 'Prepare proposal'}</Button>
    </fieldset>
    {error && <ErrorBox error={error} />}
  </form>
}
