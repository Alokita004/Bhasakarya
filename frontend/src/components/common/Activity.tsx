import { Activity as Pulse } from 'lucide-react'
import type { AuditEvent } from '../../services/api'
import { date, Empty, label, Status } from './ui'

export function Activity({ events }: { events: AuditEvent[] }) {
  if (!events.length) return <Empty>No activity recorded for this scope yet.</Empty>
  return <ol className="activity-list">{events.map(event => <li key={event.event_id}>
    <span className="activity-marker"><Pulse size={13} /></span>
    <div><div className="activity-title"><strong>{label(event.event_type)}</strong><Status value={event.outcome} /></div>
      <span className="small muted">{date(event.occurred_at)}</span>
      {event.reason_code && <div className="small">{label(event.reason_code.toLowerCase())}</div>}
      <div className="mono request-id" title={event.request_id}>Request {event.request_id}</div>
    </div>
  </li>)}</ol>
}
