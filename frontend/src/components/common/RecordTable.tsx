import { ClipboardList, PackageCheck, ShoppingCart, Warehouse } from 'lucide-react'
import type { BusinessRecord } from '../../services/api'
import { date, Empty, idText, label, Status } from './ui'
import { valueText } from './Actions'

export const icons = { work_order: ClipboardList, stock_transfer: Warehouse, procurement: ShoppingCart, stock_reservation: PackageCheck }

export function recordSummary(row: BusinessRecord) {
  if (row.kind === 'work_order') return valueText(row.payload.issue)
  if (row.kind === 'procurement') return valueText(row.payload.reason)
  if (row.kind === 'stock_transfer') return `${valueText(row.payload.part_id).toUpperCase()} · ${valueText(row.payload.quantity)} units to ${valueText(row.payload.destination_warehouse_id).toUpperCase()}`
  return `${valueText(row.payload.part_id).toUpperCase()} · ${valueText(row.payload.quantity)} units reserved`
}

export function RecordTable({ rows, select }: { rows: BusinessRecord[]; select(row: BusinessRecord): void }) {
  if (!rows.length) return <Empty>No records match this view.</Empty>
  return <div className="table-wrap"><table><thead><tr><th scope="col">Record</th><th scope="col">Details</th><th scope="col">Status</th><th scope="col">Updated</th></tr></thead>
    <tbody>{rows.map(row => {
      const Icon = icons[row.kind]
      return <tr key={row.id}><td><button className="table-link mono" title={row.id} onClick={() => select(row)}><Icon size={16} />{idText(row.id)}</button></td>
        <td><strong>{recordSummary(row)}</strong>{row.payload.priority != null && <small>{label(valueText(row.payload.priority))} priority</small>}</td>
        <td><Status value={row.status} /></td><td className="small muted">{date(row.updated_at)}</td></tr>
    })}</tbody></table></div>
}
