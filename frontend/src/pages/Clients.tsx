import { useState } from 'react'
import { Search, Users, X } from 'lucide-react'
import type { Lead } from '../lib/api'
import { AGENT_SHORT, FIT, PRIORITY, STAGE, TYPE } from '../lib/terms'
import { Empty, ErrorNote, useFetch } from '../components/ui'
import { ClientCard, ClientDrawer } from '../components/client'
import { PageHeader, go } from '../App'

const TABS = [['', 'All'], ['ACTIVE_REQUIREMENT', 'Needs services now'], ['EMERGING_SIGNAL', 'Future opportunities'], ['ICP_PROSPECT', 'Potential customers']] as const
const GROUP_LABEL: Record<string, string> = { contacted: 'Contacted', interested: 'Interested', open: 'Not contacted yet' }

export default function Clients({ query, leadId }: { query: URLSearchParams; leadId?: number }) {
  const q = Object.fromEntries(query) as Record<string, string>
  const [text, setText] = useState('')
  const params = new URLSearchParams()
  for (const k of ['type', 'priority', 'stage', 'stage_group', 'fulfillment', 'agent']) if (q[k]) params.set(k, q[k])
  if (q.search) params.set('task', q.search)
  if (text) params.set('q', text)
  const leads = useFetch<Lead[]>(`/api/leads?${params}`)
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
        <div className="relative ml-auto">
          <Search size={14} className="absolute top-2.5 left-2.5 text-muted" />
          <input aria-label="Search clients" placeholder="Search by name or need…" className="w-64 pl-8" value={text} onChange={e => setText(e.target.value)} />
        </div>
      </div>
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
