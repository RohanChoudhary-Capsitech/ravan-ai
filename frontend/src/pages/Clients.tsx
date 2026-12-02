import { useState } from 'react'
import { Link2, Search, SlidersHorizontal, Users, X } from 'lucide-react'
import { api, type Lead } from '../lib/api'
import { AGENT_SHORT, FIT, PRIORITY, STAGE, TYPE } from '../lib/terms'
import { Button, Empty, ErrorNote, useFetch } from '../components/ui'
import { ClientCard, ClientDrawer } from '../components/client'
import { PageHeader, go } from '../App'

const TABS = [['', 'All'], ['ACTIVE_REQUIREMENT', 'Needs services now'], ['EMERGING_SIGNAL', 'Future opportunities'], ['ICP_PROSPECT', 'Potential customers']] as const
const FILTERS = ['platform', 'engine', 'genre', 'service', 'country', 'project_size', 'budget', 'campaign'] as const
const PLATFORM_LABEL: Record<string, string> = { android: 'Android', ios: 'iOS', both: 'Android + iOS', other: 'Not mobile' }
const SIZE_LABEL: Record<string, string> = { small: 'Small (one developer)', medium: 'Medium (small team)', large: 'Large (agency-sized)' }
type Facets = { engine: string[]; genre: string[]; country: string[] }
const GROUP_LABEL: Record<string, string> = { contacted: 'Contacted', interested: 'Interested', open: 'Not contacted yet' }

export default function Clients({ query, leadId }: { query: URLSearchParams; leadId?: number }) {
  const q = Object.fromEntries(query) as Record<string, string>
  const [text, setText] = useState('')
  const [adding, setAdding] = useState(false)
  const [more, setMore] = useState(() => FILTERS.some(k => k !== 'campaign' && q[k]))  // open if one of them is in use
  const params = new URLSearchParams()
  for (const k of ['type', 'priority', 'stage', 'stage_group', 'fulfillment', 'agent', ...FILTERS]) if (q[k]) params.set(k, q[k])
  if (q.search) params.set('task', q.search)
  if (text) params.set('q', text)
  const leads = useFetch<Lead[]>(`/api/leads?${params}`)
  const facets = useFetch<Facets>('/api/leads/facets')
  const campaigns = useFetch<{ id: number; collection: string | null; name: string }[]>(q.campaign ? '/api/campaigns' : null)
  const openId = leadId ?? (q.open ? Number(q.open) : undefined)
  const set = (k: string, v: string) => {
    const n: Record<string, string> = { ...q, [k]: v }
    if (k !== 'open') delete n.open  // changing a filter closes the detail panel
    if (!v) delete n[k]
    go('clients', undefined, n)
  }
  // hide closed (expired, rejected, archived, won/lost) unless a stage filter asks for them
  const rows = (leads.data ?? []).filter(l => q.stage || q.stage_group || q.priority || l.priority !== 'closed')
  const closed = (leads.data?.length ?? 0) - rows.length

  const chips: [string, string][] = []
  if (q.priority) chips.push(['priority', q.priority.split(',').map(p => PRIORITY[p]?.label ?? p).join(' or ')])
  if (q.stage) chips.push(['stage', `Sales progress: ${STAGE[q.stage] ?? q.stage}`])
  if (q.stage_group) chips.push(['stage_group', GROUP_LABEL[q.stage_group] ?? q.stage_group])
  if (q.fulfillment) chips.push(['fulfillment', FIT[q.fulfillment] ?? q.fulfillment])
  if (q.agent) chips.push(['agent', `Found by ${AGENT_SHORT[q.agent] ?? q.agent}`])
  if (q.platform) chips.push(['platform', `Platform: ${PLATFORM_LABEL[q.platform] ?? q.platform}`])
  for (const k of ['engine', 'genre', 'country'] as const) if (q[k]) chips.push([k, `${k[0].toUpperCase() + k.slice(1)}: ${q[k]}`])
  if (q.service) chips.push(['service', `Service: ${q.service}`])
  if (q.project_size) chips.push(['project_size', `Size: ${SIZE_LABEL[q.project_size] ?? q.project_size}`])
  if (q.budget) chips.push(['budget', 'Budget stated'])
  if (q.campaign) { const c = campaigns.data?.find(x => String(x.id) === q.campaign); chips.push(['campaign', `From ${c?.collection ?? c?.name ?? 'a saved search'}`]) }
  if (q.search) chips.push(['search', 'From one search'])

  return <div className="mx-auto max-w-7xl pb-10">
    <PageHeader title="Clients" subtitle="Everyone RAVAN found, best first. Open a client to see why they are worth contacting and to prepare a message." />
    <div className="flex flex-col gap-4 px-8">
      <div className="flex flex-wrap items-center gap-2">
        <div role="tablist" className="flex flex-wrap gap-1 rounded-lg bg-raised p-1">
          {TABS.map(([v, label]) => <button key={v} role="tab" aria-selected={(q.type ?? '') === v} onClick={() => set('type', v)}
            className={`rounded-md px-3 py-1.5 text-[13px] ${(q.type ?? '') === v ? 'bg-surface font-medium shadow' : 'text-muted hover:text-text'}`} title={v ? TYPE[v].help : undefined}>{label}</button>)}
        </div>
        <select aria-label="Priority" value={q.priority ?? ''} onChange={e => set('priority', e.target.value)}>
          <option value="">Any priority</option><option value="high">High priority</option><option value="high,medium">High or medium</option></select>
        <select aria-label="Suitable for" value={q.fulfillment ?? ''} onChange={e => set('fulfillment', e.target.value)}>
          <option value="">Suits anyone</option>{Object.entries(FIT).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
        <select aria-label="Found by" value={q.agent ?? ''} onChange={e => set('agent', e.target.value)}>
          <option value="">Found by any AI</option>{Object.entries(AGENT_SHORT).map(([k, v]) => <option key={k} value={k}>Found by {v}</option>)}</select>
        <button type="button" aria-expanded={more} aria-controls="more-filters" onClick={() => setMore(m => !m)}
          className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-[13px] ${more ? 'border-primary text-accent' : 'border-line bg-surface hover:border-primary'}`}>
          <SlidersHorizontal size={14} />More filters</button>
        <button type="button" aria-expanded={adding} aria-controls="add-link" onClick={() => setAdding(a => !a)}
          className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-[13px] ${adding ? 'border-primary text-accent' : 'border-line bg-surface hover:border-primary'}`}>
          <Link2 size={14} />Add from a link</button>
        <div className="relative ml-auto">
          <Search size={14} className="absolute top-2.5 left-2.5 text-muted" />
          <input aria-label="Search clients" placeholder="Search by name or need…" className="w-64 pl-8" value={text} onChange={e => setText(e.target.value)} />
        </div>
      </div>
      {/* in the page flow, not floating: it can't run off-screen or cover the client cards */}
      {more && <div id="more-filters" className="grid grid-cols-1 gap-2 rounded-xl border border-line bg-surface p-3 text-[13px] sm:grid-cols-2 lg:grid-cols-3">
            <select aria-label="Platform" value={q.platform ?? ''} onChange={e => set('platform', e.target.value)}>
              <option value="">Any platform</option><option value="android">Android</option><option value="ios">iOS</option><option value="both">Android + iOS</option></select>
            <select aria-label="Project size" value={q.project_size ?? ''} onChange={e => set('project_size', e.target.value)}>
              <option value="">Any project size</option>{Object.entries(SIZE_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
            <select aria-label="Game engine" value={q.engine ?? ''} onChange={e => set('engine', e.target.value)}>
              <option value="">Any engine</option>{facets.data?.engine.map(v => <option key={v}>{v}</option>)}</select>
            <select aria-label="Genre" value={q.genre ?? ''} onChange={e => set('genre', e.target.value)}>
              <option value="">Any genre</option>{facets.data?.genre.map(v => <option key={v}>{v}</option>)}</select>
            <select aria-label="Country" value={q.country ?? ''} onChange={e => set('country', e.target.value)}>
              <option value="">Any country</option>{facets.data?.country.map(v => <option key={v}>{v}</option>)}</select>
            <input aria-label="Service" placeholder="Service, e.g. porting" defaultValue={q.service ?? ''} onKeyDown={e => e.key === 'Enter' && set('service', (e.target as HTMLInputElement).value.trim())} onBlur={e => set('service', e.target.value.trim())} />
            <label className="flex items-center gap-2"><input type="checkbox" checked={q.budget === 'stated'} onChange={e => set('budget', e.target.checked ? 'stated' : '')} />Only clients who stated a budget</label>
      </div>}
      {adding && <AddFromLink onAdded={id => { setAdding(false); leads.reload(); set('open', String(id)) }} />}
      {chips.length > 0 && <div className="flex flex-wrap gap-2">{chips.map(([k, label]) =>
        <button key={k} onClick={() => set(k, '')} className="inline-flex items-center gap-1 rounded-full bg-primary/15 px-3 py-1 text-[12px] text-accent hover:bg-primary/25">{label}<X size={12} /></button>)}</div>}
      <ErrorNote error={leads.error} />
      {leads.data && rows.length === 0 ? <Empty icon={<Users size={28} />} title="No clients here yet">
        {chips.length ? 'Nothing matches these filters. Remove a filter above.' : <>Start a search on the <a className="text-accent underline" href="#/find">Find Clients</a> page.</>}</Empty> :
        <div className="grid gap-4 md:grid-cols-2 2xl:grid-cols-3">{rows.map(l => <ClientCard key={l.id} l={l} onOpen={() => set('open', String(l.id))} />)}</div>}
      {closed > 0 && <p className="text-[12px] text-muted">{closed} closed opportunit{closed === 1 ? 'y is' : 'ies are'} hidden (expired, not genuine, archived, won or lost).</p>}
    </div>
    {openId != null && <ClientDrawer id={openId} onClose={() => set('open', '')} onChange={leads.reload} />}
  </div>
}

// For posts RAVAN's researchers cannot read themselves, e.g. LinkedIn posts behind the login wall.
function AddFromLink({ onAdded }: { onAdded: (leadId: number) => void }) {
  const [url, setUrl] = useState('')
  const [text, setText] = useState('')
  const [type, setType] = useState('ACTIVE_REQUIREMENT')
  const [err, setErr] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setErr(null)
    try { onAdded((await api.post<{ lead_id: number }>('/api/leads/from-link', { url: url.trim(), text, opportunity_type: type })).lead_id) }
    catch (x) { setErr((x as Error).message) } finally { setBusy(false) }
  }
  return <form id="add-link" onSubmit={submit} className="flex flex-col gap-2 rounded-xl border border-line bg-surface p-4 text-[13px]">
    <p className="text-muted">Found a client yourself, for example a LinkedIn post? RAVAN can't read LinkedIn behind its login, so paste the link and the post's words. It is scored like any other client and shows as found by you.</p>
    <input aria-label="Link to the post" type="url" required placeholder="https://www.linkedin.com/posts/…" value={url} onChange={e => setUrl(e.target.value)} />
    <textarea aria-label="The post's words" required minLength={20} rows={5} placeholder="Paste what the post says. The first line becomes the title." value={text} onChange={e => setText(e.target.value)} />
    <div className="flex flex-wrap items-center gap-2">
      <select aria-label="What kind of client" value={type} onChange={e => setType(e.target.value)}>
        {TABS.filter(([v]) => v).map(([v, label]) => <option key={v} value={v}>{label}</option>)}</select>
      <Button variant="primary" type="submit" disabled={busy}>{busy ? 'Adding…' : 'Add client'}</Button>
    </div>
    <ErrorNote error={err} />
  </form>
}
