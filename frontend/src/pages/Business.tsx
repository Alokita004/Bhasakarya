import { Plus, Search } from 'lucide-react'
import { useCallback, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { ActionCard, actionTitle, ProposalForm, valueText } from '../components/common/Actions'
import { RecordTable, recordSummary } from '../components/common/RecordTable'
import { Badge, Button, date, Drawer, Empty, Facts, Heading, label, LoadView, Panel, Paginator, Status } from '../components/common/ui'
import { useData } from '../hooks/useData'
import { useWorkspace } from '../providers/workspace'
import { api, type Action, type BusinessRecord, type Kind } from '../services/api'

const settings = {
  work_order: { title: 'Work Orders & Maintenance Tickets', description: 'Review and prepare maintenance work for your plant.',
    statuses: ['open','in_progress','completed','cancelled'] },
  stock_transfer: { title: 'Stock Transfers', description: 'Review sourced warehouse requests and their recorded fulfillment state.',
    statuses: ['requested','in_transit','completed','cancelled'] },
  procurement: { title: 'Procurement & Spare Parts Requisition', description: 'Review approved requisitions for verified stock shortfalls.',
    statuses: ['requested','ordered','received','cancelled'] },
  stock_reservation: { title: 'Stock Reservations', description: 'Review reserved warehouse stock.',
    statuses: ['active','released','consumed'] },
}

export function Business({ kind }: { kind: Kind }) {
  const { plant, revision, refresh } = useWorkspace()
  const [params, setParams] = useSearchParams()
  const [query, setQuery] = useState('')
  const [status, setStatus] = useState('')
  const [priority, setPriority] = useState('')
  const [page, setPage] = useState(0)
  const [action, setAction] = useState<Action>()
  const recordId = params.get('record')
  const creating = params.get('new') === '1'
  const data = useData(useCallback(signal => api.records(kind, plant, undefined, signal), [kind, plant]), revision)
  const model = settings[kind]
  const rows = (data.data ?? []).filter(row => (!status || row.status === status) && (!priority || row.payload.priority === priority) &&
    (!query || (row.id+' '+recordSummary(row)+' '+valueText(row.payload.equipment_id)).toLowerCase().includes(query.toLowerCase())))
  const count = Math.ceil(rows.length / 8)
  const currentPage = Math.min(page, Math.max(count-1, 0))
  function openNew() { setAction(undefined); setParams({ new: '1' }) }
  return <div className="page">
    <Heading title={model.title} subtitle={model.description} action={<Button variant="gradient" onClick={openNew}>
      <Plus size={18} /> New {actionTitle[kind].toLowerCase()}</Button>} />
    <LoadView load={data} retry={refresh}>{all => <>
      <div className="metrics">{model.statuses.map(item => <div className="metric" key={item}><div>{label(item)}</div>
        <strong>{all.filter(row => row.status === item).length}</strong><small>Visible records</small></div>)}</div>
      <Panel title={model.title.split(' &')[0]} action={<Badge>{rows.length} visible</Badge>}>
        <div className="filters"><label className="search-field"><Search size={17} /><input aria-label="Search records" value={query}
          placeholder="Search ID, equipment or details" onChange={event => { setQuery(event.target.value); setPage(0) }} /></label>
          <label>Status<select value={status} onChange={event => { setStatus(event.target.value); setPage(0) }}>
            <option value="">All statuses</option>{model.statuses.map(item => <option key={item} value={item}>{label(item)}</option>)}
          </select></label>
          {kind === 'work_order' && <label>Priority<select value={priority} onChange={event => { setPriority(event.target.value); setPage(0) }}>
            <option value="">All priorities</option><option value="routine">Routine</option><option value="high">High</option><option value="critical">Critical</option>
          </select></label>}
        </div>
        <RecordTable rows={rows.slice(currentPage*8, currentPage*8+8)} select={row => setParams({ record: row.id })} />
        <Paginator page={currentPage} change={setPage} count={count} />
      </Panel>
    </>}</LoadView>
    {kind === 'stock_transfer' && <Panel title="Shipment tracking"><Empty>Physical tracking is unavailable. The table shows recorded request and fulfillment status.</Empty></Panel>}
    {creating && <Drawer title={`New ${actionTitle[kind].toLowerCase()}`} description="Review the backend proposal before confirming."
      onClose={() => { setParams({}); setAction(undefined) }}>
      {action ? <ActionCard key={action.id} action={action} onChange={next => { setAction(next); refresh() }} /> :
        <BusinessForm kind={kind} onPrepared={setAction} />}
    </Drawer>}
    {recordId && <Drawer title={actionTitle[kind]} description="Read the stored record and its authorization details." onClose={() => setParams({})}>
      <RecordDetails kind={kind} id={recordId} />
    </Drawer>}
  </div>
}

function BusinessForm({ kind, onPrepared }: { kind: Kind; onPrepared(action: Action): void }) {
  const { plant, refresh, revision } = useWorkspace()
  const options = useData(useCallback(async signal => {
    const [equipment,catalog] = await Promise.all([api.assets(plant,signal), api.catalog(plant,signal)])
    return { equipment, ...catalog }
  }, [plant]), revision)
  return <LoadView load={options} retry={refresh}>{data => <ProposalForm kind={kind} plant={plant} {...data} onPrepared={onPrepared} />}</LoadView>
}

export function RecordDetails({ kind, id }: { kind: Kind; id: string }) {
  const { revision, refresh } = useWorkspace()
  const record = useData(useCallback(signal => api.record(kind,id,signal),[kind,id]),revision)
  return <LoadView load={record} retry={refresh}>{row => <RecordFacts row={row} />}</LoadView>
}

function RecordFacts({ row }: { row: BusinessRecord }) {
  const { refresh, revision, plant } = useWorkspace()
  const related = useData(useCallback(signal => api.action(row.action_id,signal),[row.action_id]),revision)
  const catalog = useData(useCallback(signal => api.catalog(plant,signal),[plant]),revision)
  const equipmentId = typeof row.payload.equipment_id === 'string' ? row.payload.equipment_id :
    typeof related.data?.payload.equipment_id === 'string' ? related.data.payload.equipment_id : ''
  const equipment = useData(useCallback(signal => api.asset(equipmentId,signal),[equipmentId]),revision,Boolean(equipmentId))
  const linkedStock = useData(useCallback(signal => api.records('stock_reservation',plant,undefined,signal),[plant]),revision,row.kind === 'work_order')
  const supplier = catalog.data?.parts.flatMap(part => part.suppliers).find(item => item.id === row.payload.supplier_id)
  return <div className="section-stack">
    <h3>{recordSummary(row)}</h3><Status value={row.status} />
    <Facts entries={[[ 'Record ID', <span className="mono break">{row.id}</span> ],
      ['Origin', label(row.data_origin)], ['Requested by', row.requested_by], ['Created', date(row.created_at)],
      ...Object.entries(row.payload).map(([key,val]): [string,React.ReactNode] => [label(key),key === 'supplier_id' && supplier ? supplier.name : valueText(val)])]} />
    <LoadView load={equipment} retry={refresh}>{asset => <Panel title="Related equipment"><Facts entries={[[ 'Asset',asset.asset_code ],['Description',asset.description]]} /></Panel>}</LoadView>
    <LoadView load={related} retry={refresh}>{action => <Panel title="Authorization"><Facts entries={[
      ['Action ID', <span className="mono break">{action.id}</span>], ['Workflow status', <Status value={action.status} />],
      ['Supervisor approval', action.approval_required ? 'Required' : 'Not required'],
      ...(row.kind === 'procurement' ? [['Verified shortfall', valueText(action.payload.quantity)],['Estimated cost','Unavailable']] as Array<[string,string]> : []),
    ]} /></Panel>}</LoadView>
    <LoadView load={linkedStock} retry={refresh}>{items => <Panel title="Related stock requests">
      {items.some(item => item.payload.work_order_id === row.id) ? items.filter(item => item.payload.work_order_id === row.id).map(item =>
        <p className="mono break" key={item.id}>{item.id} · {valueText(item.payload.part_id)}</p>) : <Empty>No linked reservation records.</Empty>}
    </Panel>}</LoadView>
  </div>
}
