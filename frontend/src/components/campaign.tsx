import { useEffect, useRef, useState } from 'react'
import { Download, Gamepad2, Loader2, Play } from 'lucide-react'
import { api, type Campaign } from '../lib/api'
import { Button, ErrorNote, ago } from './ui'
import { href } from '../App'

/** A built-in campaign (e.g. "Mobile Gaming Clients"): one-click searches, results by type, and its report. */
export function CampaignPanel({ collection, compact = false }: { collection: string; compact?: boolean }) {
  const [items, setItems] = useState<Campaign[] | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const timer = useRef<number | undefined>(undefined)
  const load = async () => {
    clearTimeout(timer.current)
    try {
      const all = (await api.get<Campaign[]>("/api/campaigns")).filter(c => c.collection === collection).sort((a, b) => a.id - b.id)
      setItems(all)
      if (all.some(c => c.running)) timer.current = window.setTimeout(load, 5000)
    } catch (e) { setErr((e as Error).message) }
  }
  useEffect(() => { load(); return () => clearTimeout(timer.current) }, [collection]) // eslint-disable-line
  async function run(c: Campaign) {
    setErr(null)
    try { await api.post(`/api/campaigns/${c.id}/run`); load() } catch (e) { setErr((e as Error).message) }
  }
  if (!items?.length) return null  // the owner deleted it, or it is still loading
  const anchor = String(items[0].id)
  const results = (type: string) => href('clients', { campaign: anchor, type })

  return <section aria-label={collection} className="rounded-2xl border border-line bg-surface p-5">
    <div className="flex flex-wrap items-start justify-between gap-3">
      <div className="flex items-center gap-3">
        <span className="grid h-10 w-10 place-items-center rounded-xl bg-primary/10 text-accent"><Gamepad2 size={20} /></span>
        <div><h2 className="font-semibold">{collection}</h2>
          <p className="text-[12px] text-muted">One-click searches for paying mobile game clients, partners and future demand.</p></div>
      </div>
      <a href={`/api/campaigns/report.md?collection=${encodeURIComponent(collection)}`} download
        className="inline-flex items-center gap-1.5 rounded-lg border border-line px-3 py-1.5 text-[13px] font-medium hover:border-primary hover:text-accent">
        <Download size={14} />Download report</a>
    </div>
    <ErrorNote error={err} />
    <ul className={`mt-4 grid gap-2 ${compact ? '' : 'md:grid-cols-2'}`}>
      {items.map(c => <li key={c.id} className="flex items-center justify-between gap-3 rounded-xl border border-line px-3 py-2.5">
        <div className="min-w-0">
          <div className="truncate text-[13px] font-medium">{c.name}</div>
          <div className="text-[11px] text-muted">{c.running ? <span className="inline-flex items-center gap-1 text-accent"><Loader2 size={11} className="animate-spin" />Searching now…</span>
            : c.last_run_at ? `Last run ${ago(c.last_run_at)}` : 'Not run yet'}</div>
        </div>
        <Button variant="primary" disabled={c.running} onClick={() => run(c)} aria-label={`Run ${c.name}`}><Play size={13} />{c.running ? 'Running' : 'Run'}</Button>
      </li>)}
    </ul>
    <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-1 text-[13px]">
      <span className="text-muted">Results:</span>
      <a className="font-medium text-accent hover:underline" href={results('ACTIVE_REQUIREMENT')}>Current requirements</a>
      <a className="font-medium text-accent hover:underline" href={results('ICP_PROSPECT')}>Potential customers</a>
      <a className="font-medium text-accent hover:underline" href={results('EMERGING_SIGNAL')}>Future opportunities</a>
    </div>
    <p className="mt-2 text-[11px] text-muted">Each search uses every ready AI researcher (a few minutes and some of your AI plan's usage). Nothing is ever sent to clients.</p>
  </section>
}
