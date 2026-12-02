import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { api } from '../lib/api'

export function useFetch<T>(url: string | null, deps: unknown[] = []) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const reload = useCallback(async () => {
    if (!url) return
    setLoading(true)
    try { setData(await api.get<T>(url)); setError(null) } catch (e) { setError((e as Error).message) } finally { setLoading(false) }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [url, ...deps])
  useEffect(() => { reload() }, [reload])
  return { data, error, loading, reload, setData }
}

export function Card({ title, actions, children, className = '' }: { title?: ReactNode; actions?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`rounded-2xl border border-line bg-surface ${className}`}>
      {title && <header className="flex items-center justify-between gap-2 border-b border-line px-5 py-3">
        <h2 className="text-[14px] font-semibold">{title}</h2>{actions}
      </header>}
      <div className="p-4">{children}</div>
    </section>
  )
}

export function Button({ children, variant = 'default', ...p }: React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: 'default' | 'primary' | 'ghost' | 'danger' }) {
  const v = {
    default: 'border border-line bg-surface hover:border-primary hover:text-accent',
    primary: 'bg-primary text-white shadow-sm shadow-primary/30 hover:brightness-110',
    ghost: 'hover:bg-raised text-muted hover:text-text',
    danger: 'border border-line bg-raised text-bad hover:border-bad',
  }[variant]
  return <button {...p} className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[13px] font-medium transition disabled:opacity-40 disabled:pointer-events-none ${v} ${p.className ?? ''}`}>{children}</button>
}

const TONES: Record<string, string> = {
  ok: 'text-ok bg-ok/10 border-ok/30', warn: 'text-warn bg-warn/10 border-warn/30', bad: 'text-bad bg-bad/10 border-bad/30',
  accent: 'text-accent bg-primary/15 border-primary/40', muted: 'text-muted bg-raised border-line',
}
export function Badge({ children, tone = 'muted', title }: { children: ReactNode; tone?: keyof typeof TONES; title?: string }) {
  return <span title={title} className={`inline-flex items-center whitespace-nowrap rounded border px-1.5 py-0.5 text-[11px] font-medium ${TONES[tone]}`}>{children}</span>
}

export const statusTone = (s: string): keyof typeof TONES =>
  ({ succeeded: 'ok', VERIFIED: 'ok', ACTIVE: 'ok', WON: 'ok', high: 'ok',
     running: 'accent', queued: 'accent', PARTIALLY_VERIFIED: 'accent', SHORTLISTED: 'accent', WATCHLIST: 'accent', medium: 'accent',
     failed: 'bad', REJECTED: 'bad', EXPIRED: 'bad', CLOSED: 'bad', LOST: 'bad',
     cancelled: 'warn', interrupted: 'warn', UNVERIFIED: 'warn', low: 'warn' } as Record<string, keyof typeof TONES>)[s] ?? 'muted'

export const TYPE_LABEL: Record<string, string> = { ACTIVE_REQUIREMENT: 'Active requirement', EMERGING_SIGNAL: 'Emerging signal', ICP_PROSPECT: 'ICP prospect' }
export const label = (s: string) => TYPE_LABEL[s] ?? s.replace(/_/g, ' ').toLowerCase().replace(/^\w/, c => c.toUpperCase())

export function Empty({ icon, title, children }: { icon?: ReactNode; title: string; children?: ReactNode }) {
  return <div className="flex flex-col items-center gap-2 py-10 text-center text-muted">
    {icon && <div className="text-primary">{icon}</div>}
    <div className="font-medium text-text">{title}</div>
    {children && <div className="max-w-md text-[13px]">{children}</div>}
  </div>
}

export function ErrorNote({ error }: { error: string | null }) {
  if (!error) return null
  return <div role="alert" className="rounded-md border border-bad/40 bg-bad/10 px-3 py-2 text-[13px] text-bad">{error}</div>
}

export const ago = (iso: string | null) => {
  if (!iso) return '—'
  const s = (Date.now() - new Date(iso).getTime()) / 1000
  if (s < 60) return 'just now'
  if (s < 3600) return `${Math.floor(s / 60)}m ago`
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`
  return `${Math.floor(s / 86400)}d ago`
}

export function Field({ label, children, hint }: { label: string; children: ReactNode; hint?: string }) {
  return <label className="flex flex-col gap-1 text-[13px]"><span className="text-muted">{label}</span>{children}{hint && <span className="text-[11px] text-muted">{hint}</span>}</label>
}
