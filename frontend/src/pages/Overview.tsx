import { Activity as Pulse, AlertTriangle, Boxes, ClipboardList, Factory, Mic2, ShieldCheck, Sparkles, Warehouse } from 'lucide-react'
import { useCallback } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Activity } from '../components/common/Activity'
import { actionTitle, businessRecordLink } from '../components/common/Actions'
import { RecordTable } from '../components/common/RecordTable'
import { date, Empty, Facts, Heading, LoadView, Panel, plantLabel } from '../components/common/ui'
import { useData } from '../hooks/useData'
import { useWorkspace } from '../providers/workspace'
import { api } from '../services/api'

export function Overview() {
  const { profile, plant, revision, refresh } = useWorkspace()
  const navigate = useNavigate()
  const snapshot = useData(useCallback(signal => api.dashboard(plant, signal), [plant]), revision)
  const records = useData(useCallback(signal => api.records('work_order', plant, undefined, signal), [plant]), revision)
  const activity = useData(useCallback(signal => api.activity(plant, undefined, signal), [plant]), revision)
  const quick = [
    ['/live', 'Identify equipment', Mic2, 'Look up an asset and its maintenance history'],
    ['/inventory', 'Check spare stock', Boxes, 'Review authorized warehouse availability'],
    ['/work-orders?new=1', 'Prepare work order', ClipboardList, 'Create a proposal for confirmation'],
    ['/transfers?new=1', 'Request transfer', Warehouse, 'Review a warehouse sourcing plan'],
  ] as const
  return <div className="page">
    <Heading title={`Welcome, ${profile.display_name}`} subtitle={`${plantLabel(plant)} · Bhasha Manufacturing operations`}
      action={<Link className="button button-gradient" to="/live"><Mic2 size={17} /> Start Bhasha Live</Link>} />
    <LoadView load={snapshot} retry={refresh}>{state => <>
      <div className="metrics">
        <Metric icon={<Factory />} title="Equipment" value={state.equipment_count} note="Assets in this plant" />
        <Metric icon={<AlertTriangle />} title="Active faults" value={state.active_fault_count} note="Open maintenance tickets" tone="warn" />
        <Metric icon={<ClipboardList />} title="Open work orders" value={(state.work_order_counts.open ?? 0) + (state.work_order_counts.in_progress ?? 0)} note="Open and in progress" />
        <Metric icon={<Boxes />} title="Stock available" value={state.inventory_counts.available ?? 0}
          note={`${state.inventory_counts.out ?? 0} out · ${state.inventory_counts.unknown ?? 0} unknown`} />
        {state.pending_approval_count != null && <Metric icon={<ShieldCheck />} title="Pending approvals" value={state.pending_approval_count} note="In your review queue" tone="violet" />}
      </div>
      <Panel className="highlight" title="WOW Moment of the Day" action={<Sparkles size={21} />}>
        {state.wow ? <div className="section-stack">
          <p>Measured voice workflow · {actionTitle[state.wow.receipt.kind]}</p>
          <Facts entries={[[ 'Started',date(state.wow.started_at) ],['Completed',date(state.wow.completed_at)],
            ['Elapsed',`${(state.wow.duration_ms / 1000).toFixed(1)} seconds`],['Documents retrieved',state.wow.documents.length],
            ['Warehouses checked',state.wow.warehouses.length],['Actions prepared / committed','1 / 1'],['Record',state.wow.receipt.record_id]]} />
          <Link className="text-link" to={businessRecordLink(state.wow.receipt.kind,state.wow.receipt.record_id)}>View workflow record</Link>
          {state.wow.correction && <Facts entries={[
            ['Equipment', `${state.wow.correction.previous_equipment_id} → ${state.wow.correction.equipment_id}`],
            ['Context corrections',state.wow.correction.count],
            ['Obsolete proposals',state.wow.correction.invalidated_count],
            ['Playback stop after detection',state.wow.correction.playback_stop_ms == null ? 'Unavailable' : `${state.wow.correction.playback_stop_ms} ms`],
          ]} />}
          {!!state.wow.timeline?.length && <details>
            <summary>Workflow timeline</summary>
            <ol className="activity-list">{state.wow.timeline.map((event,index) =>
              <li key={index}><div><strong>{event.kind.replaceAll('_',' ')}</strong><div className="small">
                {date(event.occurred_at)} · Context {event.context_version}
              </div></div></li>)}</ol>
          </details>}
        </div> : <Empty>No completed workflow with verified timing is available for this plant.</Empty>}
      </Panel>
    </>}</LoadView>
    <section className="section-stack"><h2>Quick actions</h2><div className="quick-grid">
      {quick.map(([url, title, Icon, description]) => <Link key={url} to={url} className="quick-card">
        <span className="quick-icon"><Icon size={21} /></span><strong>{title}</strong><span>{description}</span>
      </Link>)}
    </div></section>
    <div className="split-grid">
      <Panel title="Recent work orders" action={<Link className="text-link" to="/work-orders">View work orders</Link>}>
        <LoadView load={records} retry={refresh}>{rows => <RecordTable rows={rows.slice(0, 5)} select={row => navigate('/work-orders?record='+encodeURIComponent(row.id))} />}</LoadView>
      </Panel>
      <Panel title="Live agent activity" action={<Pulse size={18} />}>
        <LoadView load={activity} retry={refresh}>{items => <Activity events={items.items.slice(0, 6)} />}</LoadView>
      </Panel>
    </div>
  </div>
}

function Metric({ icon, title, value, note, tone = '' }: { icon: React.ReactNode; title: string; value: number; note: string; tone?: string }) {
  return <div className={`metric ${tone}`}><div>{title}<span>{icon}</span></div><strong>{value}</strong><small>{note}</small></div>
}
