import { useEffect, useState } from 'react'
import { Compass, Crosshair, Play, Telescope } from 'lucide-react'
import { api } from '../lib/api'
import { PRESETS, SEARCH_KIND } from '../lib/terms'
import { ErrorNote } from '../components/ui'
import { SearchCard, useSearches } from '../components/search'
import { PageHeader } from '../App'

type Engine = 'client_hunter' | 'lead_generator' | 'opportunity_radar'
const ICONS = { client_hunter: Crosshair, lead_generator: Compass, opportunity_radar: Telescope }

export default function FindClients({ engine: initial }: { engine?: string }) {
  const [engine, setEngine] = useState<Engine>((initial as Engine) in SEARCH_KIND ? initial as Engine : 'client_hunter')
  const [preset, setPreset] = useState('gamedev')
  const [objective, setObjective] = useState(PRESETS[0].objective[engine])
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  const searches = useSearches(3)
  useEffect(() => { if ((initial as Engine) in SEARCH_KIND) setEngine(initial as Engine) }, [initial])
  useEffect(() => { const p = PRESETS.find(x => x.id === preset); if (p) setObjective(p.objective[engine]) }, [engine, preset])

  async function start() {
    setBusy(true); setErr(null)
    try { await api.post('/api/searches', { engine, objective }); searches.reload() }
    catch (e) { setErr((e as Error).message) } finally { setBusy(false) }
  }

  return <div className="mx-auto max-w-6xl pb-10">
    <PageHeader title="Find Clients" subtitle="Pick what you want to find, choose a topic, and press Start. Your AI research team does the searching; you only review the results." />
    <div className="flex flex-col gap-6 px-8">
      <section aria-label="What do you want to find?">
        <h2 className="mb-2 text-[13px] font-semibold text-muted">1. What do you want to find?</h2>
        <div role="radiogroup" className="grid gap-3 md:grid-cols-3">
          {(Object.keys(SEARCH_KIND) as Engine[]).map(e => {
            const Icon = ICONS[e]; const on = e === engine
            return <button key={e} role="radio" aria-checked={on} onClick={() => setEngine(e)}
              className={`flex items-start gap-3 rounded-xl border p-4 text-left transition ${on ? 'border-primary bg-primary/10 ring-1 ring-primary' : 'border-line bg-surface hover:border-primary/60'}`}>
              <Icon size={22} className="mt-0.5 shrink-0 text-accent" />
              <div><div className="font-semibold">{SEARCH_KIND[e].title}</div><p className="mt-0.5 text-[12px] text-muted">{SEARCH_KIND[e].desc}</p></div>
            </button>
          })}
        </div>
      </section>

      <section aria-label="Topic">
        <h2 className="mb-2 text-[13px] font-semibold text-muted">2. Choose a topic</h2>
        <div className="flex flex-wrap gap-2">
          {PRESETS.map(p => <button key={p.id} onClick={() => setPreset(p.id)} aria-pressed={preset === p.id}
            className={`rounded-full border px-3.5 py-1.5 text-[13px] ${preset === p.id ? 'border-primary bg-primary text-white' : 'border-line bg-surface hover:border-primary/60'}`}>{p.label}</button>)}
        </div>
        <details className="mt-3">
          <summary className="cursor-pointer text-[12px] text-muted">Adjust the search description (optional)</summary>
          <textarea rows={3} value={objective} onChange={e => { setObjective(e.target.value); setPreset('') }} className="mt-2 w-full" aria-label="Search description" />
        </details>
      </section>

      <section>
        <h2 className="mb-2 text-[13px] font-semibold text-muted">3. Start</h2>
        <button onClick={start} disabled={busy || objective.trim().length < 3}
          className="inline-flex items-center gap-2 rounded-lg bg-primary px-5 py-3 text-[15px] font-semibold text-white shadow-lg shadow-primary/30 hover:brightness-110 disabled:opacity-50">
          <Play size={17} />{busy ? 'Starting…' : `Start: ${SEARCH_KIND[engine].title}`}</button>
        <p className="mt-2 max-w-2xl text-[12px] text-muted">Every available AI researcher works on this at the same time, because they find different things. Your search description and business profile are sent to those AI services; your client list stays on this computer.</p>
        <div className="mt-2"><ErrorNote error={err} /></div>
      </section>

      <section aria-label="Searches" className="flex flex-col gap-3">
        <h2 className="text-[13px] font-semibold text-muted">Your recent searches</h2>
        <ErrorNote error={searches.error} />
        {searches.data?.length === 0 && <p className="text-[13px] text-muted">No searches yet.</p>}
        <div className="flex flex-col gap-2">{searches.data?.map(s => <SearchCard key={s.id} s={s} />)}</div>
        {searches.data?.some(s => s.status === 'running') && <p className="text-[11px] text-muted">A careful search takes 2–10 minutes. You can leave this page; results are saved automatically.</p>}
      </section>
    </div>
  </div>
}
