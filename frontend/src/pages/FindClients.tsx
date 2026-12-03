import { useEffect, useState } from 'react'
import { Compass, Crosshair, Pause, Play, Repeat, Telescope, Trash2 } from 'lucide-react'
import { api, type Campaign } from '../lib/api'
import { PRESETS, SEARCH_KIND } from '../lib/terms'
import { Button, ErrorNote, ago, useFetch } from '../components/ui'
import { SearchCard, useSearches } from '../components/search'
import { CampaignPanel } from '../components/campaign'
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
  const saved = useFetch<Campaign[]>('/api/campaigns')
  const [repeat, setRepeat] = useState(0)
  const [sites, setSites] = useState('')
  useEffect(() => { if ((initial as Engine) in SEARCH_KIND) setEngine(initial as Engine) }, [initial])
  useEffect(() => { const p = PRESETS.find(x => x.id === preset); if (p) setObjective(p.objective[engine]) }, [engine, preset])

  async function start() {
    setBusy(true); setErr(null)
    try {
      const allowed_sources = sites.split(/[\s,]+/).filter(Boolean)
      if (repeat) {
        const name = `${SEARCH_KIND[engine].title} · ${PRESETS.find(p => p.id === preset)?.label ?? 'Custom'}`
        await api.post('/api/campaigns', { name, engine, objective, allowed_sources, every_days: repeat, run_now: true }); saved.reload()
      } else await api.post('/api/searches', { engine, objective, allowed_sources })
      searches.reload()
    }
    catch (e) { setErr((e as Error).message) } finally { setBusy(false) }
  }

  return <div className="mx-auto max-w-6xl pb-10">
    <PageHeader title="Find Clients" subtitle="Pick what you want to find, choose a topic, and press Start. Your AI research team does the searching; you only review the results." />
    <div className="flex flex-col gap-6 px-8">
      <CampaignPanel collection="Mobile Gaming Clients" />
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
        <label className="mt-3 block max-w-2xl text-[13px]">
          <span className="font-medium">Only search these websites (optional)</span>
          <input aria-label="Only search these websites" className="mt-1 w-full" placeholder="e.g. itch.io, reddit.com/r/gameDevClassifieds"
            value={sites} onChange={e => setSites(e.target.value)} />
          <span className="mt-1 block text-[12px] text-muted">Leave empty to search everywhere. Separate websites with commas. Results from any other website are left out.</span>
        </label>
      </section>

      <section>
        <h2 className="mb-2 text-[13px] font-semibold text-muted">3. Start</h2>
        <div className="flex flex-wrap items-center gap-3">
        <button onClick={start} disabled={busy || objective.trim().length < 3}
          className="inline-flex items-center gap-2 rounded-lg bg-primary px-5 py-3 text-[15px] font-semibold text-white shadow-lg shadow-primary/30 hover:brightness-110 disabled:opacity-50">
          <Play size={17} />{busy ? 'Starting…' : `Start: ${SEARCH_KIND[engine].title}`}</button>
        <label className="flex items-center gap-2 text-[13px]"><Repeat size={15} className="text-muted" />
          <select aria-label="Repeat this search" value={repeat} onChange={e => setRepeat(Number(e.target.value))}>
            {REPEAT.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
        </div>
        <p className="mt-2 max-w-2xl text-[12px] text-muted">Every available AI researcher works on this at the same time, because they find different things. Your search description and business profile are sent to those AI services; your client list stays on this computer.</p>
        <div className="mt-2"><ErrorNote error={err} /></div>
      </section>

      {!!saved.data?.some(c => !c.collection) && <section aria-label="Repeating searches" className="flex flex-col gap-2">
        <h2 className="text-[13px] font-semibold text-muted">Repeating searches</h2>
        <ErrorNote error={saved.error} />
        {saved.data.filter(c => !c.collection).map(c => <SavedRow key={c.id} c={c} onChange={() => { saved.reload(); searches.reload() }} />)}
        <p className="text-[11px] text-muted">Repeating searches run while RAVAN is open. If RAVAN was closed when one was due, it runs once, about a minute after you open RAVAN again.</p>
      </section>}

      <section aria-label="Searches" className="flex flex-col gap-3">
        <h2 className="text-[13px] font-semibold text-muted">Your recent searches</h2>
        <ErrorNote error={searches.error} />
        {searches.data?.length === 0 && <p className="text-[13px] text-muted">No searches yet.</p>}
        <div className="flex flex-col gap-2">{searches.data?.map(s => <SearchCard key={s.id} s={s} />)}</div>
        <a href="#/searches" className="text-[13px] text-accent underline">See all your searches</a>
        {searches.data?.some(s => s.status === 'running') && <p className="text-[11px] text-muted">A careful search takes 2–10 minutes. You can leave this page; results are saved automatically.</p>}
      </section>
    </div>
  </div>
}

const REPEAT: [number, string][] = [[0, 'Just once'], [1, 'Repeat every day'], [7, 'Repeat every week']]
const every = (d: number) => d === 1 ? 'Every day' : d === 7 ? 'Every week' : d ? `Every ${d} days` : 'Only when you press Run'

function SavedRow({ c, onChange }: { c: Campaign; onChange: () => void }) {
  const [err, setErr] = useState<string | null>(null)
  const act = async (fn: () => Promise<unknown>) => { setErr(null); try { await fn(); onChange() } catch (e) { setErr((e as Error).message) } }
  const next = c.next_run_at && new Date(c.next_run_at)
  return <div className="flex flex-wrap items-center gap-x-4 gap-y-1 rounded-xl border border-line bg-surface px-4 py-3">
    <Repeat size={17} className={`shrink-0 ${c.enabled ? 'text-accent' : 'text-muted'}`} />
    <div className="min-w-0 flex-1">
      <div className="font-medium">{c.name}</div>
      <div className="text-[12px] text-muted">{c.enabled ? every(c.every_days) : 'Paused'}
        {c.running ? ' · running now' : c.last_run_at ? ` · last run ${ago(c.last_run_at)}` : ''}
        {c.enabled && !c.running && next && ` · next ${next <= new Date() ? 'within a few minutes' : next.toLocaleString()}`}</div>
      {err && <div className="text-[12px] text-bad">{err}</div>}
    </div>
    <div className="flex gap-2">
      <Button disabled={c.running} onClick={() => act(() => api.post(`/api/campaigns/${c.id}/run`))}><Play size={13} />Run now</Button>
      <Button onClick={() => act(() => api.patch(`/api/campaigns/${c.id}`, { enabled: !c.enabled }))}>{c.enabled ? <><Pause size={13} />Pause</> : <><Play size={13} />Resume</>}</Button>
      <Button aria-label={`Delete ${c.name}`} onClick={() => confirm(`Stop repeating "${c.name}"? Clients it already found are kept.`) && act(() => api.del(`/api/campaigns/${c.id}`))}><Trash2 size={13} /></Button>
    </div>
  </div>
}
