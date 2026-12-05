import createClient from 'openapi-fetch'
import { signOut } from 'firebase/auth'
import type { components, paths } from '../types/openapi'
import { config } from './config'
import { auth } from './firebase'

type Schema = components['schemas']
export type Profile = Schema['Profile']
export type Equipment = Schema['Equipment']
export type CatalogPart = Schema['CatalogPart']
export type Stock = Schema['StockRow']
export type Decision = Schema['StockDecision']
export type Proposal = Schema['Proposal']
export type Action = Schema['Action']
export type Receipt = Schema['Receipt']
export type BusinessRecord = Schema['Record']
export type AuditEvent = Schema['AuditEvent']
export type Citation = Schema['Citation']
export type DocumentSummary = Schema['DocumentSummary']
export type ContextProfile = Schema['ContextProfile']
export type AgentEvent = Schema['AgentEvent']
export type AgentResult = Schema['AgentResult']
export type Kind = Proposal['kind']

export class ApiError extends Error {
  constructor(message: string, public status: number, public code = 'REQUEST_FAILED', public requestId?: string) {
    super(message)
  }
}

const apiClient = createClient<paths>({
  baseUrl: config.backend,
  fetch: async (request) => {
    const user = auth.currentUser
    if (!user) throw new ApiError('Sign in to continue.', 401, 'AUTH_REQUIRED')
    const retry = request.clone()
    const send = async (input: Request, force: boolean) => {
      input.headers.set('Authorization', 'Bearer ' + await user.getIdToken(force))
      return fetch(input)
    }
    try {
      const response = await send(request, false)
      if (response.status !== 401 || auth.currentUser !== user) return response
      const refreshed = await send(retry, true)
      if (refreshed.status === 401 && auth.currentUser === user) await signOut(auth)
      return refreshed
    } catch (error) {
      if (request.signal.aborted) throw error
      throw new ApiError('The local service could not be reached. Check the backend and try again.', 0, 'NETWORK_ERROR')
    }
  },
})

function result<T>({ data, error, response }: { data?: T; error?: unknown; response: Response }): T {
  if (response.ok && data !== undefined) return data
  const failure = (error && typeof error === 'object' && 'error' in error ? error.error : null) as
    { message?: string; code?: string; request_id?: string } | null
  throw new ApiError(response.status >= 500 ? 'A local backend dependency is unavailable. Try again.' :
    failure?.message ?? (response.status === 422 ? 'Check the submitted fields.' : 'The request could not be completed.'),
  response.status, failure?.code, failure?.request_id ?? response.headers.get('X-Request-ID') ?? undefined)
}

const actionHeader = (key: string) => ({ 'Idempotency-Key': key })
const pageQuery = (plant_id: string, status?: string, cursor?: string) => ({ plant_id, status, cursor, limit: 100 })
const pathForKind = {
  work_order: '/api/v1/work-orders',
  stock_transfer: '/api/v1/transfers',
  procurement: '/api/v1/procurement-requests',
  stock_reservation: '/api/v1/reservations',
} as const

export async function allPages<T>(load: (cursor?: string) => Promise<{ items: T[]; next_cursor?: string | null }>) {
  const rows: T[] = []
  const visited = new Set<string>()
  let cursor: string | undefined
  do {
    const page = await load(cursor)
    rows.push(...page.items)
    cursor = page.next_cursor ?? undefined
    if (cursor && visited.has(cursor)) throw new ApiError('The server returned a repeated page.', 500)
    if (cursor) visited.add(cursor)
  } while (cursor)
  return rows
}

export const api = {
  currentContext: (session_id: string, signal?: AbortSignal) =>
    apiClient.GET('/api/v1/contexts/{session_id}', { signal, params:{ path:{ session_id } } }).then(result),
  actionAcknowledgement: (action_id: string, locale: 'en-IN' | 'hi-IN' | 'hinglish', signal?: AbortSignal) =>
    apiClient.POST('/api/v1/actions/{action_id}/voice-ack', { signal, params:{ path:{ action_id }, query:{ locale } }, parseAs:'blob' }).then(result),
  voiceActions: (session_id: string, context_version: number, signal?: AbortSignal) =>
    apiClient.GET('/api/v1/contexts/{session_id}/voice-actions', { signal, params:{ path:{ session_id }, query:{ context_version } } }).then(result),
  voiceTicket: (body: Schema['VoiceTicketInput'], signal?: AbortSignal) =>
    apiClient.POST('/api/v1/voice/tickets', { body, signal }).then(result),
  agentConfig: (signal?: AbortSignal) => apiClient.GET('/api/v1/agent/config', { signal }).then(result),
  agentTurn: (session_id: string, body: Schema['AgentInput'], signal?: AbortSignal) =>
    apiClient.POST('/api/v1/contexts/{session_id}/agent-turns', { params: { path: { session_id } }, body, signal }).then(result),
  profile: (signal?: AbortSignal) => apiClient.GET('/api/v1/auth/me', { signal }).then(result),
  dashboard: (plant_id: string, signal?: AbortSignal) => apiClient.GET('/api/v1/dashboard', { signal, params: { query: { plant_id } } }).then(result),
  assets: (plant_id: string, signal?: AbortSignal) => allPages(cursor => apiClient.GET('/api/v1/equipment', {
    signal, params: { query: { plant_id, limit: 100, cursor } },
  }).then(result)),
  asset: (equipment_id: string, signal?: AbortSignal) => apiClient.GET('/api/v1/equipment/{equipment_id}', { signal, params: { path: { equipment_id } } }).then(result),
  history: (equipment_id: string, signal?: AbortSignal) => apiClient.GET('/api/v1/equipment/{equipment_id}/history', { signal, params: { path: { equipment_id } } }).then(result),
  catalog: (plant_id: string, signal?: AbortSignal) => apiClient.GET('/api/v1/catalog', { signal, params: { query: { plant_id } } }).then(result),
  stock: (plant_id: string, part_id: string, warehouse_id?: string, signal?: AbortSignal) =>
    apiClient.GET('/api/v1/inventory', { signal, params: { query: { plant_id, part_id, warehouse_id, limit: 100 } } }).then(result),
  decision: (body: Schema['StockInput'], signal?: AbortSignal) => apiClient.POST('/api/v1/inventory/decisions', { body, signal }).then(result),
  records: (kind: Kind, plant: string, status?: string, signal?: AbortSignal) => allPages(cursor => apiClient.GET(pathForKind[kind], {
    signal, params: { query: pageQuery(plant, status, cursor) },
  }).then(result)),
  record: (kind: Kind, record_id: string, signal?: AbortSignal) => {
    const paths = {
      work_order: '/api/v1/work-orders/{record_id}', stock_transfer: '/api/v1/transfers/{record_id}',
      stock_reservation: '/api/v1/reservations/{record_id}', procurement: '/api/v1/procurement-requests/{record_id}',
    } as const
    return apiClient.GET(paths[kind], { signal, params: { path: { record_id } } }).then(result)
  },
  documents: (plant_id: string, signal?: AbortSignal) => allPages(cursor => apiClient.GET('/api/v1/knowledge/documents', {
    signal, params: { query: { plant_id, limit: 100, cursor } },
  }).then(result)),
  search: (body: Schema['SearchInput'], signal?: AbortSignal) => apiClient.POST('/api/v1/knowledge/search', { body, signal }).then(result),
  document: (document_id: string, revision: string, signal?: AbortSignal) =>
    apiClient.GET('/api/v1/knowledge/documents/{document_id}/revisions/{revision}', {
      signal, params: { path: { document_id, revision } }, parseAs: 'text',
    }).then(result),
  approvals: (plant_id: string, signal?: AbortSignal) => allPages(cursor => apiClient.GET('/api/v1/approvals', {
    signal, params: { query: { plant_id, limit: 100, cursor } },
  }).then(result)),
  activity: (plant_id: string, action_id?: string, signal?: AbortSignal) =>
    apiClient.GET('/api/v1/activity', { signal, params: { query: { plant_id, action_id, limit: 12 } } }).then(result),
  audit: (plant_id: string, action_id: string, signal?: AbortSignal) =>
    apiClient.GET('/api/v1/audit', { signal, params: { query: { plant_id, action_id, limit: 12 } } }).then(result),
  openContext: (body: Schema['OpenContext']) => apiClient.POST('/api/v1/contexts', { body }).then(result),
  reviseContext: (session_id: string, body: Schema['ReviseContext']) =>
    apiClient.PATCH('/api/v1/contexts/{session_id}', { body, params: { path: { session_id } } }).then(result),
  prepare: (body: Proposal, key: string) => apiClient.POST('/api/v1/actions', { body, headers: actionHeader(key) }).then(result),
  action: (action_id: string, signal?: AbortSignal) => apiClient.GET('/api/v1/actions/{action_id}', { signal, params: { path: { action_id } } }).then(result),
  confirm: (action: Action, key: string) => apiClient.POST('/api/v1/actions/{action_id}/confirm', {
    params: { path: { action_id: action.id } }, headers: actionHeader(key),
    body: { decision: 'confirm', payload_hash: action.payload_hash, context_version: action.context_version },
  }).then(result),
  cancel: (action: Action, key: string) => apiClient.POST('/api/v1/actions/{action_id}/cancel', {
    params: { path: { action_id: action.id } }, headers: actionHeader(key), body: {},
  }).then(result),
  review: (action: Action, decision: 'approve' | 'reject', reason: string, key: string) =>
    apiClient.POST('/api/v1/actions/{action_id}/approval', {
      params: { path: { action_id: action.id } }, headers: actionHeader(key),
      body: { decision, reason, payload_hash: action.payload_hash },
    }).then(result),
}
