import { Activity as Pulse, AudioLines, BookOpen, Camera, CircleStop, ClipboardList, Factory, Mic2, Search, Send, Sparkles } from 'lucide-react'
import { motion, useReducedMotion } from 'framer-motion'
import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { Activity } from '../components/common/Activity'
import { ActionCard, actionTitle, businessRecordLink, ProposalForm, type DraftDefaults } from '../components/common/Actions'
import { ActionAcknowledgement } from '../components/common/ActionAcknowledgement'
import { Badge, Button, Drawer, Empty, ErrorBox, Facts, Heading, label, LoadView, Panel, Status } from '../components/common/ui'
import { useData } from '../hooks/useData'
import { useMicrophone } from '../hooks/useMicrophone'
import { useLiveVoice, type VoiceTurn } from '../hooks/useLiveVoice'
import { usePreferences } from '../providers/preferences'
import { useWorkspace } from '../providers/workspace'
import { api, type Action, type AgentEvent, type AgentResult, type Citation, type ContextProfile, type Decision, type Equipment, type Kind } from '../services/api'
import { StockRows } from './Inventory'
import { SourceDrawer } from './Knowledge'

type Turn = { id: string; text: string; equipmentId?: string; citations: Citation[]; agent?: AgentResult; voice?: VoiceTurn }
const locales = { English:'en-IN', 'हिंदी':'hi-IN', Hinglish:'hinglish' } as const
type VoiceState = 'Disconnected' | 'Connecting' | 'Connected' | 'Listening' | 'Processing' | 'Speaking' | 'Interrupted' | 'Error'

function findAsset(text: string, assets: Equipment[]) {
  const words = text.toLowerCase().match(/[a-z0-9][a-z0-9-]*/g) ?? []
  return words.reverse().map(word => assets.find(row => row.asset_code.toLowerCase() === word || row.id === word)).find(Boolean)
}

export function Live() {
  const { plant,revision,refresh } = useWorkspace()
  const preferences = usePreferences()
  const mic = useMicrophone(preferences.device,preferences.noise)
  const voice = useLiveVoice()
  const reducedMotion = useReducedMotion()
  const [context,renderContext] = useState<ContextProfile>()
  const activeContext = useRef<ContextProfile | undefined>(undefined)
  const [part,setPart] = useState('')
  const [warehouse,setWarehouse] = useState('')
  const [quantity,setQuantity] = useState(1)
  const [checking,setChecking] = useState(false)
  const [interrupted,setInterrupted] = useState(false)
  const [changing,setChanging] = useState(false)
  const [error,setError] = useState<Error>()
  const [notice,setNotice] = useState('')
  const [text,setText] = useState('')
  const [turns,setTurns] = useState<Turn[]>([])
  const [processing,setProcessing] = useState(false)
  const [decision,setDecision] = useState<{ value: Decision; part: string; warehouse: string; revision: number }>()
  const [draft,setDraft] = useState<{ kind: Kind; defaults: DraftDefaults }>()
  const [action,setAction] = useState<Action>()
  const [invalidated,setInvalidated] = useState<Action>()
  const [citation,setCitation] = useState<Citation>()
  const [useAgent,setUseAgent] = useState(false)
  const [allowProposal,setAllowProposal] = useState(false)
  const [acoustic,setAcoustic] = useState(false)
  const [agentEvents,setAgentEvents] = useState<AgentEvent[]>([])
  const [spokenOutcome,setSpokenOutcome] = useState<string>()
  const [recovering,setRecovering] = useState(false)
  const attempt = useRef<{ fingerprint: string; id: string } | undefined>(undefined)
  const guard = useRef(false)
  const outstanding = useRef<AbortController | null>(null)
  useEffect(() => () => outstanding.current?.abort(),[])
  const options = useData(useCallback(async signal => {
    const [equipment,catalog] = await Promise.all([api.assets(plant,signal),api.catalog(plant,signal)])
    return { equipment, ...catalog }
  },[plant]),revision)
  const agentConfig = useData(api.agentConfig,0)
  const native = agentConfig.data?.voice_enabled === true
  const voiceBusy = ['connecting','listening','processing','speaking','interrupting'].includes(voice.phase)
  const equipment = options.data?.equipment.find(row => row.id === context?.equipment_id)
  const equipmentId = context?.equipment_id ?? ''
  const latestTurn = turns.at(-1)
  const currentIssue = latestTurn?.equipmentId === equipmentId ? latestTurn?.text : undefined
  const warehouseId = warehouse || options.data?.warehouses[0]?.id || ''
  const compatible = options.data?.parts.filter(row => row.equipment_ids.includes(equipmentId)) ?? []
  const selectedPart = compatible.find(row => row.id === part)?.id ?? ''
  const history = useData(useCallback(signal => api.history(equipmentId,signal),[equipmentId]),revision,Boolean(equipmentId))
  const stock = useData(useCallback(signal => api.stock(plant,selectedPart,undefined,signal),[plant,selectedPart]),revision,Boolean(selectedPart))
  const activeActionId = action?.id || invalidated?.id
  const activity = useData(useCallback(signal => api.activity(plant,activeActionId,signal),[plant,activeActionId]),revision)
  const voiceState: VoiceState = voice.phase === 'speaking' ? 'Speaking' : voice.phase === 'processing' ? 'Processing' :
    voice.phase === 'listening' || mic.state === 'listening' ? 'Listening' : voice.phase === 'connecting' || mic.state === 'connecting' || changing ? 'Connecting' :
    processing || checking ? 'Processing' : error || mic.state === 'error' || options.error ? 'Error' : interrupted ? 'Interrupted' :
    options.loading ? 'Connecting' : options.data ? 'Connected' : 'Disconnected'
  const currentDecision = decision?.part === selectedPart && decision.warehouse === warehouseId &&
    decision.revision === context?.context_version && decision.value.demand_quantity === quantity ? decision.value : undefined

  function setContext(next: ContextProfile) {
    activeContext.current = next
    renderContext(next)
  }

  async function applyEquipment(next: string, correctedQuantity?: number) {
    if (!next || (context?.equipment_id === next && correctedQuantity === undefined)) return context
    voice.close()
    setChanging(true)
    setDecision(undefined)
    setPart('')
    setDraft(undefined)
    setNotice('')
    setError(undefined)
    try {
      const updated = context ? await api.reviseContext(context.session_id, { equipment_id:next, context_version:context.context_version,
        quantity:correctedQuantity }).then(change => {
        setAgentEvents(previous => [...change.events,...previous].slice(0,24))
        return change
      }) : await api.openContext({ plant_id:plant,equipment_id:next })
      setContext(updated)
      if (action && updated.context_version !== context?.context_version) {
        if (action.status === 'proposed') {
          setNotice('The previous proposal is locked to the earlier equipment context.')
          try { setInvalidated(await api.action(action.id)) } catch { setInvalidated(undefined) }
        } else setInvalidated(action)
        setAction(undefined)
      }
      refresh()
      return updated
    } catch (failure) { setError(failure as Error); return undefined }
    finally { setChanging(false) }
  }

  async function selectEquipment(id: string) {
    if (guard.current) return
    guard.current = true
    try { await applyEquipment(id) } finally { guard.current = false }
  }

  async function send(event: FormEvent) {
    event.preventDefault()
    const query = text.trim()
    if (!query || guard.current || voiceBusy || !options.data) return
    guard.current = true
    mic.stop()
    setInterrupted(false)
    setError(undefined)
    setProcessing(true)
    const controller = new AbortController()
    outstanding.current = controller
    try {
      const matched = findAsset(query,options.data.equipment)
      const next = matched && context?.equipment_id !== matched.id ? await applyEquipment(matched.id) : context
      if (matched && !next) return
      if (useAgent) {
        if (!next) { setError(new Error('Select equipment before asking the agent.')); return }
        const locale = locales[preferences.language]
        const canDraft = allowProposal && action?.status !== 'proposed' && action?.status !== 'awaiting_approval'
        const fingerprint = JSON.stringify([next.session_id,next.context_version,query,locale,canDraft])
        if (attempt.current?.fingerprint !== fingerprint) attempt.current = { fingerprint,id:crypto.randomUUID() }
        const id = attempt.current.id
        const reply = await api.agentTurn(next.session_id,{ context_version:next.context_version,turn_id:id,
          text:query,locale,allow_proposal:canDraft },controller.signal)
        if (reply.context_version !== next.context_version || controller.signal.aborted) return
        setAgentEvents(previous => [...reply.events].reverse().concat(previous).slice(0,24))
        setTurns(previous => [...previous,{ id,text:query,equipmentId:next.equipment_id,citations:reply.citations,agent:reply }])
        if (reply.proposal) { setAction(reply.proposal); setDraft(undefined); refresh() }
        setAllowProposal(false)
        attempt.current = undefined
      } else {
        const answer = await api.search({ plant_id:plant,query,equipment_id:next?.equipment_id,limit:4 },controller.signal)
        setTurns(previous => [...previous,{ id:crypto.randomUUID(),text:query,equipmentId:next?.equipment_id,citations:answer.citations }])
      }
      setText('')
    } catch (failure) { if (!controller.signal.aborted) setError(failure as Error) }
    finally { guard.current = false; setProcessing(false) }
  }

  async function recommend(event: FormEvent) {
    event.preventDefault()
    if (!context || !selectedPart || !warehouseId || guard.current) return
    guard.current = true
    setChecking(true)
    setDecision(undefined)
    setError(undefined)
    const controller = new AbortController()
    outstanding.current = controller
    try {
      const value = await api.decision({ plant_id:plant,warehouse_id:warehouseId,part_id:selectedPart,
        equipment_id:context.equipment_id,quantity },controller.signal)
      setDecision({ value,part:selectedPart,warehouse:warehouseId,revision:context.context_version })
    } catch (failure) { if (!controller.signal.aborted) setError(failure as Error) }
    finally { guard.current = false; setChecking(false) }
  }

  function prepare(kind: Kind, defaults: DraftDefaults = {}) {
    if (!context || voiceBusy || changing || processing || checking || action?.status === 'proposed') return
    setDraft({ kind,defaults:{ equipment:context.equipment_id, ...defaults } })
  }
  function prepareRecommendation(value: Decision) {
    const kind = value.recommendation === 'alternative' ? value.alternative_recommendation : value.recommendation
    if (kind && kind !== 'unknown' && kind !== 'escalate') prepare(kind,{
      warehouse:value.warehouse_id, part:value.alternative_part_id || value.part_id,
      quantity:value.demand_quantity, primary:value.alternative_part_id ? value.part_id : undefined,
    })
  }

  function useVoiceButton() {
    if (!native) {
      if (mic.state === 'listening') { mic.stop(); setInterrupted(true) }
      else { setInterrupted(false); void mic.start() }
      return
    }
    if (voice.phase === 'listening') { voice.finish(); return }
    if (voice.phase === 'interrupting') return
    if (voice.phase === 'processing' || voice.phase === 'speaking') { voice.interrupt(); return }
    if (!context) { setError(new Error('Select equipment before starting native voice.')); return }
    setError(undefined)
    const canDraft = allowProposal && action?.status !== 'proposed' && action?.status !== 'awaiting_approval'
    setAllowProposal(false)
    void voice.start({ context,plant,locale:locales[preferences.language],device:preferences.device,noise:preferences.noise,
      allowProposal:canDraft,acoustic,proposed:setAction,change:(next,obsolete) => {
        setContext(next)
        setDecision(undefined)
        setDraft(undefined)
        setPart('')
        setNotice(obsolete.length ? 'Equipment or request context corrected. Previous proposal invalidated.' : 'Request context corrected.')
        setAction(previous => previous?.context_version === next.context_version ? previous : undefined)
        if (obsolete.length) void api.action(obsolete[0]).then(setInvalidated).catch(() => undefined)
        refresh()
      },complete:turn => {
        const resolved = turn.context ?? context
        if (turn.events.length) setAgentEvents(previous => [...turn.events].reverse().concat(previous).slice(0,24))
        if (turn.decision) {
          const value = turn.decision
          setPart(value.part_id)
          setWarehouse(value.warehouse_id)
          setQuantity(value.demand_quantity)
          setDecision({ value,part:value.part_id,warehouse:value.warehouse_id,revision:resolved.context_version })
        }
        if (turn.action) {
          setAction(turn.action)
          const demand = turn.action.payload.demand_quantity ?? turn.action.payload.quantity
          if (typeof demand === 'number') setQuantity(demand)
          setDraft(undefined)
          refresh()
        }
        if (turn.user || turn.agent || turn.citations.length) setTurns(previous => [...previous,{
          id:crypto.randomUUID(),text:turn.user,equipmentId:resolved.equipment_id,citations:turn.citations,voice:turn }])
      } })
  }
  const voiceLabel = native
    ? voice.phase === 'listening' ? 'Finish speaking' : voice.phase === 'processing' || voice.phase === 'speaking' ? 'Interrupt reply' : 'Start native voice'
    : mic.state === 'listening' ? 'Stop microphone' : 'Start microphone'

  const draftQuantity = action?.payload.demand_quantity ?? action?.payload.quantity

  async function recoverVoiceAction() {
    if (!context || guard.current) return
    setRecovering(true)
    guard.current = true
    setNotice('')
    setError(undefined)
    try {
      const current = await api.currentContext(context.session_id)
      const result = await api.voiceActions(current.session_id,current.context_version)
      setContext(current)
      setDecision(undefined)
      const latest = result.items.find(item => item.context_version === current.context_version)
      setAction(latest)
      setInvalidated(result.items.find(item => item.status === 'invalidated' && item.context_version < current.context_version))
      if (latest) refresh()
      else setNotice('No voice actions were recorded for this session.')
    } catch (failure) { setError(failure as Error) }
    finally { setRecovering(false); guard.current = false }
  }

  return <div className="page live-page">
    <Heading title="Bhasha Live" subtitle="Equipment context, cited knowledge and authorized actions."
      action={<Badge>{voiceState === 'Connected' ? 'Local backend connected' : voiceState}</Badge>} />
    <div className="live-grid">
      <Panel title="Agent activity" className="live-activity" action={<Pulse size={17} />}>
        {agentEvents.length > 0 && <ol className="activity-list" aria-label="Agent tool activity">{agentEvents.map((event,index) =>
          <li key={`${event.occurred_at}-${index}`}><div><strong>{label(event.kind)}</strong>
            {event.code && <div className="small">{label(event.code.toLowerCase())}</div>}</div></li>)}</ol>}
        <LoadView load={activity} retry={refresh}>{result => <Activity events={result.items} />}</LoadView>
      </Panel>
      <div className="live-main section-stack">
        <Panel className="voice-hero">
          <div className="voice-hero-top"><div><h2>Ask BhashaKarya</h2><p>Local equipment and knowledge tools</p></div><Badge>{preferences.language}</Badge></div>
          <div className="orb-stage">
            <motion.div className={`orb ${voiceState === 'Listening' || voiceState === 'Speaking' ? 'orb-active' : ''}`}
              animate={{ scale: reducedMotion ? 1 : 1 + (native ? voice.level : mic.level) * .15 }} transition={{ type:'spring',stiffness:110,damping:13 }}>
              <span className="orb-core"><Sparkles size={30} /></span></motion.div>
            <div className="wave" aria-hidden="true">{Array.from({ length:27 },(_,index) =>
              <i key={index} style={{ height: `${4 + (voiceState === 'Listening' ? (native ? voice.level : mic.level) : .12) *
                (8 + 35*Math.sin((index+1)*Math.PI/28) * (.4+(index%5)/8))}px` }} />)}</div>
            <strong role="status">{native ? (voice.phase === 'off' ? 'Gemini Live voice available' : label(voice.phase)) :
              mic.state === 'listening' ? 'Listening · local microphone' : 'Text and equipment workspace'}</strong>
            <p className="small muted">{native ? 'Select equipment, start voice, then finish speaking. Demo audio is sent to Gemini.' :
              'Type a question or choose an asset. The microphone previews input levels.'}</p>
          </div>
          <form className="voice-dock" onSubmit={send}>
            <Button className="mic-button" variant="gradient" aria-label={voiceLabel}
              disabled={mic.state === 'connecting' || voice.phase === 'connecting' || voice.phase === 'interrupting' || changing || processing || checking}
              onClick={useVoiceButton}>{voiceBusy || mic.state === 'listening' ? <CircleStop size={22} /> : <Mic2 size={22} />}</Button>
            <input aria-label="Type a request" value={text} onChange={event => setText(event.target.value)}
              maxLength={500} placeholder="Try: C-07 conveyor overheating" />
            <Button type="submit" aria-label={useAgent ? 'Ask agent' : 'Search request'} variant="primary" disabled={!options.data || !text.trim() || voiceBusy || processing || changing || checking}><Send size={18} /></Button>
          </form>
          {agentConfig.data && <div className="button-row">
            <label><input type="checkbox" checked={useAgent} disabled={processing} onChange={event => setUseAgent(event.target.checked)} />
              {agentConfig.data.provider === 'gemini_live' ? 'Use Gemini for synthetic demo text' : 'Use mock text agent'}</label>
            {native && <label><input type="checkbox" checked={allowProposal}
              disabled={voiceBusy || processing || action?.status === 'proposed' || action?.status === 'awaiting_approval'}
              onChange={event => setAllowProposal(event.target.checked)} /> Allow one proposal</label>}
            {native && <label><input type="checkbox" checked={acoustic} disabled={voiceBusy}
              onChange={event => { voice.close(); setAcoustic(event.target.checked) }} /> Interrupt by speaking</label>}
            {native && voice.phase !== 'off' && voice.phase !== 'error' && <Button onClick={voice.close}>Disconnect voice</Button>}
          </div>}
          {mic.message && <ErrorBox error={mic.message} />}
          {voice.error && <ErrorBox error={voice.error} />}
          {voice.interruption && <p role="status">Playback stopped after speech was detected
            {voice.interruption.providerMs != null ? ' · Gemini acknowledged interruption' : ''}.</p>}
        </Panel>

        {error && <ErrorBox error={error} />}
        {notice && <p className="notice" role="status">{notice}</p>}
        {invalidated && <ActionCard key={invalidated.id} action={invalidated} disabled={invalidated.status === 'proposed'}
          onChange={updated => { setInvalidated(updated); refresh() }} />}
        {action && <ActionCard key={action.id} action={action} disabled={voiceBusy || changing || processing || checking}
          onChange={updated => {
            const current = activeContext.current
            if (current && updated.session_id === current.session_id && updated.context_version !== current.context_version) {
              if (updated.status !== 'proposed') setInvalidated(updated)
              refresh()
              return
            }
            if (updated.status !== action.status) setSpokenOutcome(`${updated.id}:${updated.status}`)
            setAction(updated)
            refresh()
          }} />}
        {native && action?.workflow && <ActionAcknowledgement action={action} blocked={voiceBusy}
          key={`${action.id}:${action.status}:${preferences.language}`} locale={locales[preferences.language]}
          auto={spokenOutcome === `${action.id}:${action.status}`} />}
        {native && !voiceBusy && context && (voice.phase === 'error' || !action) && <Button disabled={recovering} onClick={() => void recoverVoiceAction()}>
          Recover latest voice action</Button>}
        {typeof draftQuantity === 'number' && action?.status === 'proposed' && context &&
          <form className="button-row" onSubmit={event => { event.preventDefault(); void applyEquipment(context.equipment_id,quantity) }}>
            <label>Correct draft quantity<input type="number" min={1} max={10000} required
              value={Number.isNaN(quantity) ? '' : quantity} onChange={event => setQuantity(event.target.valueAsNumber)} /></label>
            <Button type="submit" disabled={voiceBusy || changing || processing || checking || quantity === draftQuantity}>Apply quantity correction</Button>
          </form>}
        <Panel title="Transcript" action={<Badge>{native ? 'Voice and text' : 'Text fallback'}</Badge>}>
          {(voice.transcript.user || voice.transcript.agent) && <div className="transcript" aria-label="Live voice transcript">
            {voice.transcript.user && <p><strong>You</strong> {voice.transcript.user}</p>}
            {voice.transcript.agent && <p><strong>Gemini</strong> {voice.transcript.agent}</p>}
          </div>}
          {!turns.length ? <Empty>Your typed requests and retrieved passages will appear here.</Empty> :
            <div className="transcript">{turns.map(turn => <article key={turn.id}>
              <div className="transcript-user"><strong>You</strong><p>{turn.text}</p></div>
              <div className="transcript-answer"><strong>{turn.voice ? 'Gemini Live · voice' : turn.agent ? (turn.agent.provider === 'gemini_live' ? 'Gemini Live · text tools' : 'Mock text agent') : 'Knowledge search'}</strong>
                {turn.voice && <><p>{turn.voice.agent}</p>
                  {turn.voice.decision && <Facts entries={[[ 'Recommendation',label(turn.voice.decision.recommendation) ],['Part',turn.voice.decision.part_id]]} />}
                  {turn.voice.rows.length > 0 && <StockRows rows={turn.voice.rows} />}
                  {turn.voice.requests?.records.map(record => <p key={record.record_id}><Link className="text-link" to={businessRecordLink(record.kind,record.record_id)}>
                    {actionTitle[record.kind]} · {label(record.status)}</Link></p>)}
                  {turn.voice.requests?.requests.filter(item => item.status !== 'succeeded').map(item => <p key={item.id}>
                    <Button onClick={() => void api.action(item.id).then(setAction).catch(failure => setError(failure))}>
                      {actionTitle[item.kind]} · {label(item.status)}</Button></p>)}</>}
                {turn.agent && <><p role={turn.agent.error_code ? 'alert' : undefined}>{turn.agent.message}</p>
                  {turn.agent.decision && <Facts entries={[[ 'Recommendation',label(turn.agent.decision.recommendation) ],
                    ['Part',turn.agent.decision.part_id],['Alternative',turn.agent.decision.alternative_part_id],['Shortfall',turn.agent.decision.shortfall]]} />}
                  {turn.agent.inventory.length > 0 && <><strong>Warehouse stock · {turn.agent.inventory[0].part_id.toUpperCase()}</strong>
                    <StockRows rows={turn.agent.inventory} /></>}</>}
                {!turn.voice && !turn.agent && !turn.citations.length && <p className="muted">No relevant passages found in this scope.</p>}
                {turn.citations.map(item => <button key={item.document_id+item.revision} className="citation" onClick={() => setCitation(item)}>
                    <BookOpen size={16} /><span><strong>{item.title}</strong><small>{item.locator.section}</small><span>{item.snippet}</span></span>
                  </button>)}</div>
            </article>)}</div>}
        </Panel>
      </div>
      <div className="live-context section-stack">
        <Panel title="Equipment context" action={<Factory size={17} />}>
          <LoadView load={options} retry={refresh}>{data => <div className="form-stack">
            <label>Equipment<select value={equipmentId} onChange={event => void selectEquipment(event.target.value)} disabled={changing || processing || checking}>
              <option value="" disabled>Select equipment</option>{data.equipment.map(item => <option key={item.id} value={item.id}>{item.asset_code} · {label(item.type)}</option>)}
            </select></label>
            {equipment && <><Status value={equipment.status} /><p>{equipment.description}</p>
              <Facts entries={[[ 'Asset', equipment.asset_code ],['Criticality',label(equipment.criticality)],['Context revision',context?.context_version]]} />
              <Button disabled={voiceBusy || changing || processing || action?.status === 'proposed'} onClick={() => prepare('work_order',{ issue:currentIssue })}><ClipboardList size={16} /> Prepare work order</Button></>}
          </div>}</LoadView>
          <LoadView load={history} retry={refresh}>{rows => rows.items.length ? <div className="history">
            <strong>Latest maintenance ticket</strong><small className="mono">{rows.items[0].ticket_code}</small><p>{rows.items[0].summary}</p>
          </div> : <Empty>No equipment history recorded.</Empty>}</LoadView>
        </Panel>
        <Panel title="Inventory context" action={<Search size={17} />}>
          {context ? <form className="form-stack" onSubmit={recommend}>
            <label>Spare part<select required value={selectedPart} onChange={event => { setPart(event.target.value); setDecision(undefined) }}>
              <option value="">Select compatible part</option>{compatible.map(row => <option key={row.id} value={row.id}>{row.sku} · {row.name}</option>)}
            </select></label>
            <label>Warehouse<select required value={warehouseId} onChange={event => { setWarehouse(event.target.value); setDecision(undefined) }}>
              {options.data?.warehouses.map(row => <option key={row.id} value={row.id}>{row.name}</option>)}
            </select></label>
            <label>Requested quantity<input type="number" min={1} max={10000} value={Number.isNaN(quantity) ? '' : quantity}
              onChange={event => { setQuantity(event.target.valueAsNumber); setDecision(undefined) }} required /></label>
            <Button type="submit" disabled={voiceBusy || checking || changing || processing || !selectedPart}>{checking ? 'Checking…' : 'Check recommendation'}</Button>
          </form> : <Empty>Select equipment to check compatible parts.</Empty>}
          <LoadView load={stock} retry={refresh}>{data => <StockRows rows={data.items} />}</LoadView>
          {currentDecision && <div className="decision"><strong>{label(currentDecision.recommendation)}</strong>
            <Facts entries={[[ 'Local coverage',currentDecision.local_coverage ],['Remote coverage',currentDecision.remote_coverage],
              ['Shortfall',currentDecision.shortfall],...(currentDecision.alternative_part_id ? [['Alternative',currentDecision.alternative_part_id]] as Array<[string,string]> : [])]} />
            {currentDecision.recommendation === 'unknown' ? <p>Fresh observations are required before proposing an action.</p> :
              currentDecision.recommendation === 'escalate' ? <p>Follow the site's approved escalation procedure.</p> :
              <Button variant="primary" disabled={action?.status === 'proposed'} onClick={() => prepareRecommendation(currentDecision)}>Prepare recommended action</Button>}
          </div>}
        </Panel>
        <Panel title="Bhasha Vision" action={<Camera size={17} />}><Button disabled><AudioLines size={15} /> Camera identification unavailable</Button></Panel>
      </div>
    </div>
    {draft && options.data && context && <Drawer title={actionTitle[draft.kind]} description="Prepare a pending action for this equipment context." onClose={() => setDraft(undefined)}>
      <ProposalForm kind={draft.kind} plant={plant} {...options.data} defaults={draft.defaults} context={context}
        onPrepared={prepared => { setAction(prepared); setDraft(undefined); refresh() }} />
    </Drawer>}
    {citation && <SourceDrawer entry={citation} close={() => setCitation(undefined)} />}
  </div>
}
