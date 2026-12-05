import { BookOpen, Database, FileText, Search, Upload, Mic2 } from 'lucide-react'
import { useCallback, useState, type FormEvent } from 'react'
import { Badge, Button, Drawer, Empty, Facts, Heading, label, LoadView, Panel, Paginator } from '../components/common/ui'
import { useData } from '../hooks/useData'
import { useWorkspace } from '../providers/workspace'
import { api, type Citation, type DocumentSummary } from '../services/api'

type Entry = DocumentSummary | Citation
const categories = ['', 'sop','manual','policy','ticket'] as const
type Category = typeof categories[number]

export function Knowledge() {
  const { plant, revision, refresh } = useWorkspace()
  const [query, setQuery] = useState('')
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState<Category>('')
  const [selected, select] = useState<Entry>()
  const [page, setPage] = useState(0)
  const records = useData(useCallback(signal => api.documents(plant, signal), [plant]), revision)
  const results = useData(useCallback(signal => api.search({ plant_id:plant, query:search, kinds:category ? [category] : undefined, limit:20 },signal),
    [plant,search,category]),revision,Boolean(search))
  const entries: Entry[] = search ? results.data?.citations ?? [] : (records.data ?? []).filter(row => !category || row.kind === category)
  const count = Math.ceil(entries.length / 8)
  const current = Math.min(page,Math.max(count-1,0))
  const activeLoad = search ? { data:results.data, loading:results.loading,error:results.error } :
    { data:records.data,loading:records.loading,error:records.error }
  function submit(event: FormEvent) { event.preventDefault(); setSearch(query.trim()); setPage(0) }

  return <div className="page">
    <Heading title="Enterprise Knowledge Base" subtitle="Search the local library and inspect the source behind each citation."
      action={<Button disabled><Upload size={16} /> Upload unavailable</Button>} />
    <div className="metrics">
      <div className="metric"><div>Accessible documents <BookOpen size={19} /></div><strong>{records.data?.length ?? '—'}</strong><small>Published revisions in this plant</small></div>
      <div className="metric"><div>Retrieval <Database size={19} /></div><strong className="metric-word">Local</strong><small>Scoped FastAPI search</small></div>
      <div className="metric"><div>Source archive <FileText size={19} /></div><strong className="metric-word">Synthetic</strong><small>Versioned reference documents</small></div>
    </div>
    <Panel className="knowledge-search" title="Search documents">
      <form className="filters" onSubmit={submit}><label className="search-field"><Search size={18} /><input aria-label="Knowledge search" placeholder="Try conveyor overheating or spare-parts procedure"
        maxLength={500} value={query} onChange={event => setQuery(event.target.value)} /></label><Button type="submit" variant="primary">Search</Button>
        {search && <Button onClick={() => { setQuery(''); setSearch(''); setPage(0) }}>Clear search</Button>}</form>
      <div className="chip-row">{categories.map(value => <button key={value} className="chip" aria-pressed={category === value}
        onClick={() => { setCategory(value); setPage(0) }}>{value === 'sop' ? 'SOP' : value ? label(value) : 'All documents'}</button>)}</div>
    </Panel>
    <div className="split-grid knowledge-grid">
      <Panel title={search ? 'Relevant passages' : 'Document library'} action={<Badge>{entries.length} visible</Badge>}>
        {activeLoad.loading ? <Empty>Loading documents…</Empty> : activeLoad.error ?
          <LoadView load={{ loading:false,error:activeLoad.error }} retry={refresh}>{() => null}</LoadView> :
          !entries.length ? <Empty>No matching documents in this scope.</Empty> :
          <div className="document-grid">{entries.slice(current*8,current*8+8).map(item =>
            <button className="document-card" key={item.document_id+'~'+item.revision} onClick={() => select(item)}>
              <span className="quick-icon"><FileText size={20} /></span><span><strong>{item.title}</strong>
                <small className="mono">{item.document_id.toUpperCase()} · {item.revision} · {item.kind.toUpperCase()}</small>
                {'snippet' in item && <span className="doc-passage">{item.snippet}</span>}</span>
            </button>)}</div>}
        <Paginator page={current} count={count} change={setPage} />
      </Panel>
      <Panel title="Bhasha Memory" action={<Mic2 size={18} />}>
        <Empty>Voice SOP submission and publishing are unavailable.</Empty>
        <p className="muted small">The document library uses local retrieval. Gemini Enterprise indexing is unavailable.</p>
      </Panel>
    </div>
    {selected && <SourceDrawer key={selected.document_id+selected.revision} entry={selected} close={() => select(undefined)} />}
  </div>
}

export function SourceDrawer({ entry, close }: { entry: Entry; close(): void }) {
  const { revision, refresh } = useWorkspace()
  const source = useData(useCallback(signal => api.document(entry.document_id,entry.revision,signal),
    [entry.document_id,entry.revision]),revision)
  return <Drawer title={entry.title} description="Authorized local document source." onClose={close}>
    <Facts entries={[[ 'Document ID',entry.document_id ],['Version',entry.revision],['Type',label(entry.kind)],['Origin',label(entry.data_origin)]]} />
    {'snippet' in entry && <Panel title={entry.locator.section ?? 'Cited passage'}><p>{entry.snippet}</p></Panel>}
    <LoadView load={source} retry={refresh}>{text => <pre className="source-text">{text}</pre>}</LoadView>
  </Drawer>
}
