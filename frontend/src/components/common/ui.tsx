import * as Dialog from '@radix-ui/react-dialog'
import { CircleAlert, ChevronLeft, ChevronRight, LoaderCircle, X } from 'lucide-react'
import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { useRef } from 'react'
import type { Load } from '../../hooks/useData'
import { ApiError } from '../../services/api'

export function Button({ children, variant = 'secondary', className = '', type = 'button', ...props }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: 'primary' | 'secondary' | 'ghost' | 'gradient' }) {
  return <button type={type} className={`button button-${variant} ${className}`} {...props}>{children}</button>
}

export function Heading({ title, subtitle, action }: { title: string; subtitle?: string; action?: ReactNode }) {
  return <header className="page-heading"><div><h1>{title}</h1>{subtitle && <p>{subtitle}</p>}</div>{action}</header>
}

export function Panel({ title, action, children, className = '' }:
  { title?: string; action?: ReactNode; children: ReactNode; className?: string }) {
  return <section className={`panel ${className}`}>
    {(title || action) && <div className="panel-heading">{title && <h2>{title}</h2>}{action}</div>}
    {children}
  </section>
}

export const label = (text: string) => text.replaceAll('_', ' ').replace(/^./, c => c.toUpperCase())
export const plantLabel = (id: string) => id.replace(/^plant-([a-z])$/, (_, letter: string) => 'Plant ' + letter.toUpperCase())
export const date = (stamp?: string | null) => stamp ? new Date(stamp).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' }) : '—'
export const idText = (value: string) => value.length <= 23 ? value.toUpperCase() : value.slice(0, 18) + '…'

export function Badge({ children, tone = '' }: { children: ReactNode; tone?: string }) {
  return <span className={`badge ${tone ? 'badge-'+tone : ''}`}>{children}</span>
}

export function Status({ value }: { value: string }) {
  const tone = ['succeeded','active','completed','received','known','available','connected'].includes(value) ? 'good' :
    ['failed','cancelled','invalidated','rejected','expired','out'].includes(value) ? 'bad' :
    ['awaiting_approval','unknown','proposed','requested','in_progress','critical'].includes(value) ? 'warn' : ''
  return <Badge tone={tone}>{label(value)}</Badge>
}

export function Empty({ children }: { children: ReactNode }) {
  return <div className="empty">{children}</div>
}

export function ErrorBox({ error, retry }: { error: Error | string; retry?: () => void }) {
  return <div className="error-box" role="alert"><CircleAlert size={18} /><div>
    <strong>{typeof error === 'string' ? error : error.message}</strong>
    {error instanceof ApiError && error.requestId && <div className="mono">Request {error.requestId}</div>}
  </div>{retry && <Button onClick={retry}>Retry</Button>}</div>
}

export function Loading({ text = 'Loading…' }: { text?: string }) {
  return <div className="empty loader" role="status"><LoaderCircle size={19} /> {text}</div>
}

export function LoadView<T>({ load, children, retry }: { load: Load<T>; children: (data: T) => ReactNode; retry?: () => void }) {
  if (load.loading) return <Loading />
  if (load.error) return <ErrorBox error={load.error} retry={retry} />
  return load.data !== undefined ? children(load.data) : null
}

export function Drawer({ title, description, onClose, children }:
  { title: string; description?: string; onClose(): void; children: ReactNode }) {
  const trigger = useRef(document.activeElement)
  return <Dialog.Root open onOpenChange={open => { if (!open) onClose() }}>
    <Dialog.Portal>
      <Dialog.Overlay className="overlay" />
      <Dialog.Content className="drawer" onCloseAutoFocus={event => {
        event.preventDefault()
        const element = trigger.current
        if (element instanceof HTMLElement && element !== document.body && element.isConnected) element.focus()
        else document.getElementById('main')?.focus()
      }}>
        <div className="drawer-header"><div>
          <Dialog.Title>{title}</Dialog.Title>
          <Dialog.Description>{description ?? 'Review the details below.'}</Dialog.Description>
        </div><Dialog.Close asChild><Button aria-label="Close details" variant="ghost"><X size={20} /></Button></Dialog.Close></div>
        <div className="drawer-content">{children}</div>
      </Dialog.Content>
    </Dialog.Portal>
  </Dialog.Root>
}

export function Facts({ entries }: { entries: Array<[string, ReactNode]> }) {
  return <dl className="facts">{entries.map(([term, value]) => <div key={term}><dt>{term}</dt><dd>{value ?? '—'}</dd></div>)}</dl>
}

export function Paginator({ page, count, change }: { page: number; count: number; change(page: number): void }) {
  if (count <= 1) return null
  return <div className="pager"><Button onClick={() => change(page - 1)} disabled={page <= 0} aria-label="Previous page"><ChevronLeft size={16} /></Button>
    <span>Page {page + 1} of {count}</span>
    <Button onClick={() => change(page + 1)} disabled={page >= count - 1} aria-label="Next page"><ChevronRight size={16} /></Button>
  </div>
}
