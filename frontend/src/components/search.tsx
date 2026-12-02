import { useEffect, useRef, useState } from 'react'
import { AlertTriangle, CheckCircle2, Loader2 } from 'lucide-react'
import { api, type Search } from '../lib/api'
import { RESEARCH_STAGE, SEARCH_KIND, plainProblem } from '../lib/terms'
import { ago } from './ui'
import { href } from '../App'

/** Recent searches; polls every 3 s only while one is running. */
export function useSearches(limit = 5) {
  const [data, setData] = useState<Search[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const timer = useRef<number | undefined>(undefined)
  const load = async () => {
    try {
      const s = await api.get<Search[]>(`/api/searches?limit=${limit}`)
      setData(s); setError(null)
      if (s.some(x => x.status === 'running')) timer.current = window.setTimeout(load, 3000)
    } catch (e) { setError((e as Error).message) }
  }
  useEffect(() => { load(); return () => clearTimeout(timer.current) }, []) // eslint-disable-line
  return { data, error, reload: () => { clearTimeout(timer.current); load() } }
}

const ORDER = ['queued', 'searching', 'checking', 'organising', 'done']

/** One compact row per search. Per-researcher logs and sources live in Advanced view → Research Runs. */
export function SearchCard({ s }: { s: Search }) {
  const running = s.status === 'running'
  // While running, show the step of the researcher that is furthest behind (the search isn't done until it is).
  const active = s.researchers.filter(r => ['queued', 'running'].includes(r.status))
  const stage = active.map(r => r.stage ?? 'queued').sort((a, b) => ORDER.indexOf(a) - ORDER.indexOf(b))[0]
  const problem = s.researchers.find(r => r.problem)?.problem

  return <div className={`flex flex-wrap items-center gap-x-4 gap-y-1 rounded-xl border px-4 py-3 ${running ? 'border-primary/60 bg-primary/5' : 'border-line bg-surface'}`}>
    {running ? <Loader2 size={18} className="shrink-0 animate-spin text-accent" />
      : s.status === 'done' ? <CheckCircle2 size={18} className="shrink-0 text-ok" /> : <AlertTriangle size={18} className="shrink-0 text-warn" />}
    <div className="min-w-0 flex-1">
      <div className="font-medium">{s.campaign ?? SEARCH_KIND[s.engine]?.title ?? 'Search'} <span className="text-[12px] font-normal text-muted">· {ago(s.created_at)}</span></div>
      <div className="text-[12px] text-muted">
        {running ? RESEARCH_STAGE[stage] ?? 'Working…'
          : s.status === 'done' ? `Found ${s.new_clients} new client${s.new_clients === 1 ? '' : 's'}`
          : plainProblem(problem)}
      </div>
    </div>
    {s.status === 'done' && s.new_clients > 0 && <a href={href('clients', { search: s.id })}
      className="rounded-md bg-primary px-3 py-1.5 text-[12px] font-medium text-white hover:brightness-110">See clients</a>}
  </div>
}
