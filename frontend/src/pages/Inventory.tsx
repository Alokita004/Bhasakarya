import { Download, PackagePlus, Search } from 'lucide-react'
import { useCallback, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { ActionCard, actionTitle, ProposalForm } from '../components/common/Actions'
import { Badge, Button, date, Drawer, Empty, Facts, Heading, LoadView, Panel, Paginator, plantLabel, Status } from '../components/common/ui'
import { useData } from '../hooks/useData'
import { useWorkspace } from '../providers/workspace'
import { api, type Action, type CatalogPart, type Kind, type Stock } from '../services/api'
import { RecordDetails } from './Business'

const materialKinds = ['stock_reservation','stock_transfer','procurement'] as const

export function Inventory() {
  const { plant, revision, refresh } = useWorkspace()
  const [params, setParams] = useSearchParams()
  const [query, setQuery] = useState('')
  const [page, setPage] = useState(0)
  const [selectedId, select] = useState('')
  const [warehouse, setWarehouse] = useState('')
  const [status, setStatus] = useState('')
  const [kind, setKind] = useState<Kind>()
  const [action, setAction] = useState<Action>()
  const [details, setDetails] = useState(false)
  const options = useData(useCallback(async signal => {
    const [catalog,equipment] = await Promise.all([api.catalog(plant,signal),api.assets(plant,signal)])
    return { ...catalog, equipment }
  }, [plant]), revision)
  const selected = options.data?.parts.find(part => part.id === selectedId) ?? options.data?.parts[0]
  const partId = selected?.id ?? ''
  const stock = useData(useCallback(signal => api.stock(plant,partId,undefined,signal),[plant,partId]),revision,Boolean(partId))
  const filteredStock = (stock.data?.items ?? []).filter(row =>
    (!status || stockStatus(row) === status) && (!warehouse || row.warehouse_id === warehouse))
  const recordId = params.get('record')

  function open(kind: Kind) { setKind(kind); setAction(undefined) }
  return <div className="page">
    <Heading title="Inventory Management" subtitle="Find spare parts and verify availability across authorized warehouses."
      action={<Button variant="gradient" onClick={() => open('stock_reservation')} disabled={!selected}><PackagePlus size={18} /> Reserve stock</Button>} />
    <LoadView load={options} retry={refresh}>{data => {
      const parts = data.parts.filter(part => (part.sku+' '+part.name+' '+part.suppliers.map(row => row.name).join(' ')).toLowerCase().includes(query.toLowerCase()))
      const count = Math.ceil(parts.length / 9)
      const current = Math.min(page,Math.max(count-1,0))
      return <>
        <div className="metrics">
          <div className="metric"><div>Spare catalog</div><strong>{data.parts.length}</strong><small>Active part records</small></div>
          <div className="metric"><div>Local warehouses</div><strong>{data.warehouses.length}</strong><small>{plantLabel(plant)}</small></div>
          <div className="metric"><div>Verified available units</div><strong>{stock.data ? (stock.data.items.every(row => row.availability === 'known') ?
            stock.data.items.reduce((total,row) => total+(row.available_qty ?? 0),0) : '—') : '—'}</strong><small>{selected?.sku ?? 'Select a part'}</small></div>
        </div>
        <div className="split-grid inventory-grid">
          <Panel title="Spare parts catalog" action={<Badge>{parts.length} matches</Badge>}>
            <div className="filters"><label className="search-field"><Search size={17} /><input aria-label="Search spare parts" value={query} placeholder="Search SKU, part or supplier"
              onChange={event => { setQuery(event.target.value);setPage(0) }} /></label></div>
            {!parts.length ? <Empty>No parts match your search.</Empty> :
              <div className="table-wrap"><table><thead><tr><th>Spare part</th><th>Compatible equipment</th><th>Suppliers</th></tr></thead>
                <tbody>{parts.slice(current*9,current*9+9).map(part => <tr key={part.id} className={part.id === partId ? 'selected-row' : ''}>
                  <td><button className="table-link" onClick={() => select(part.id)}><span className="mono">{part.sku}</span> {part.name}</button></td>
                  <td>{part.equipment_ids.length}</td><td>{part.suppliers.length}</td>
                </tr>)}</tbody></table></div>}
            <Paginator count={count} page={current} change={setPage} />
          </Panel>
          {selected && <Panel title={selected.name} className="context-panel" action={<Badge>{selected.sku}</Badge>}>
            <PartFacts part={selected} equipment={data.equipment} parts={data.parts} />
            <div className="filters compact">
              <label>Warehouse<select value={warehouse} onChange={event => setWarehouse(event.target.value)}>
                <option value="">All authorized warehouses</option>{(stock.data?.items ?? []).map(row => <option key={row.warehouse_id}
                  value={row.warehouse_id}>{data.warehouses.find(site => site.id === row.warehouse_id)?.name ?? row.warehouse_id.toUpperCase()}</option>)}
              </select></label>
              <label>Stock status<select value={status} onChange={event => setStatus(event.target.value)}>
                <option value="">All statuses</option><option value="available">Available</option><option value="out">Out of stock</option><option value="unknown">Unknown</option>
              </select></label>
            </div>
            <LoadView load={stock} retry={refresh}>{() => <StockRows rows={filteredStock} />}</LoadView>
            <div className="button-row">
              <Button onClick={() => setDetails(true)}>Part details</Button>
              {materialKinds.map(value => <Button key={value} onClick={() => open(value)}>{actionTitle[value]}</Button>)}
              <Button variant="ghost" disabled={!filteredStock.length} onClick={() => exportStock(filteredStock)}><Download size={16} /> CSV</Button>
            </div>
          </Panel>}
        </div>
      </>
    }}</LoadView>
    {kind && <Drawer title={actionTitle[kind]} onClose={() => setKind(undefined)}>
      {action ? <ActionCard key={action.id} action={action} onChange={next => { setAction(next); refresh() }} /> :
        <LoadView load={options} retry={refresh}>{values =>
          <ProposalForm kind={kind} plant={plant} {...values}
            defaults={{ part:partId,warehouse:values.warehouses.some(site => site.id === warehouse) ? warehouse : undefined }} onPrepared={setAction} />}
        </LoadView>}
    </Drawer>}
    {recordId && <Drawer title="Stock reservation" onClose={() => setParams({})}><RecordDetails kind="stock_reservation" id={recordId} /></Drawer>}
    {details && selected && options.data && <Drawer title={selected.name} description={selected.sku} onClose={() => setDetails(false)}>
      <PartFacts part={selected} equipment={options.data.equipment} parts={options.data.parts} />
      <Panel title="Warehouse observations"><LoadView load={stock} retry={refresh}>{data => <StockRows rows={data.items} />}</LoadView></Panel>
    </Drawer>}
  </div>
}

function PartFacts({ part, equipment, parts }: { part: CatalogPart; equipment: Array<{ id: string; asset_code: string }>; parts: CatalogPart[] }) {
  const asset = (id: string) => equipment.find(row => row.id === id)?.asset_code ?? id
  const replacements = Object.entries(part.alternatives).map(([key,ids]) =>
    asset(key)+' · '+ids.map(id => parts.find(row => row.id === id)?.sku ?? id).join(', '))
  return <Facts entries={[
    ['Unit',part.unit], ['Suppliers',part.suppliers.map(row => row.name).join(', ') || 'None listed'],
    ['Compatible equipment',part.equipment_ids.map(asset).join(', ') || 'None for this plant'],
    ['Approved alternatives',replacements.join(' / ') || 'None for this plant'],
  ]} />
}

export function stockStatus(row: Stock) {
  return row.availability !== 'known' || row.available_qty == null ? 'unknown' : row.available_qty > 0 ? 'available' : 'out'
}
export function StockRows({ rows }: { rows: Stock[] }) {
  if (!rows.length) return <Empty>No warehouse observations match.</Empty>
  return <div className="stock-list">{rows.map(row => <div key={row.warehouse_id}>
    <div><strong>{row.warehouse_id.toUpperCase()}</strong><small>{plantLabel(row.plant_id)} · {date(row.as_of)}</small></div>
    <span>{row.availability !== 'known' || row.available_qty == null ? '—' : row.available_qty}</span><Status value={stockStatus(row)} />
  </div>)}</div>
}
export function stockCsv(rows: Stock[]) {
  const field = (value: string | number | null | undefined) => {
    const text = String(value ?? '')
    const formula = /^[\s]*[=+@-]/.test(text)
    return '"' + (formula ? "'" + text : text).replaceAll('"','""') + '"'
  }
  return [['plant_id','warehouse_id','part_id','availability','available_qty','as_of','data_origin'],
    ...rows.map(row => [row.plant_id,row.warehouse_id,row.part_id,row.availability,
      row.availability === 'known' ? row.available_qty : undefined,row.as_of,row.data_origin])]
    .map(row => row.map(field).join(',')).join('\r\n')
}
function exportStock(rows: Stock[]) {
  const url = URL.createObjectURL(new Blob([stockCsv(rows)],{ type:'text/csv;charset=utf-8' }))
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = 'bhashakarya-stock.csv'
  anchor.click()
  window.setTimeout(() => URL.revokeObjectURL(url),1000)
}
