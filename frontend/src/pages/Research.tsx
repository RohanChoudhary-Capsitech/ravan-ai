import { useEffect, useRef, useState } from 'react'
import { AlertTriangle, Ban, ListChecks, Play, RotateCcw, Square } from 'lucide-react'
import { api, type Agent, type Task, type TaskEvent } from '../lib/api'
import { Badge, Button, Card, Empty, ErrorNote, Field, ago, label, statusTone, useFetch } from '../components/ui'
import { PageHeader, go } from '../App'

type Engine = 'client_hunter' | 'lead_generator' | 'opportunity_radar'
const META: Record<Engine, { title: string; subtitle: string; objective: string }> = {
  client_hunter: {
    title: 'Client Hunter', subtitle: 'Find people and organisations asking for your services right now.',
    objective: 'Find recent genuine paid game development opportunities outside Upwork: people or organisations looking to hire a game developer, studio, porting or co-development partner, and open public tenders for game or gamification work.',
  },
  lead_generator: {
    title: 'Lead Generator', subtitle: 'Find organisations matching your ideal customer profile — prospects, not confirmed buyers.',
    objective: 'Find EdTech companies and corporate training providers that could benefit from educational games or gamification, and explain the specific evidence for each.',
  },
  opportunity_radar: {
    title: 'Opportunity Radar', subtitle: 'Detect events that may create future demand. Predictions, not guarantees.',
    objective: 'Find game studios and publishers that announced funding, platform expansion (e.g. console or mobile ports) or new game launches in the last 60 days that could create demand for porting, co-development or staff augmentation.',
  },
}
const ACTIVE = ['queued', 'running']

export default function Research({ engine, taskId }: { engine: Engine | null; taskId?: string }) {
  const tasks = useFetch<Task[]>('/api/tasks?limit=200')
  const [selected, setSelected] = useState<string | undefined>(taskId)
  useEffect(() => setSelected(taskId), [taskId])
  const list = (tasks.data ?? []).filter(t => !engine || t.engine === engine)
  const meta = engine ? META[engine] : null

  return <>
    <PageHeader title={meta ? `Custom research: ${meta.title}` : 'Research Runs & Logs'} subtitle={meta?.subtitle ?? 'Every research assignment, its real process events, outputs and failures.'}
      actions={engine ? <div className="flex gap-1 rounded-lg bg-raised p-1">{(Object.keys(META) as Engine[]).map(e =>
        <a key={e} href={`#/custom/${e}`} className={`rounded-md px-3 py-1.5 text-[13px] ${e === engine ? 'bg-surface font-medium shadow' : 'text-muted'}`}>{META[e].title}</a>)}</div> : undefined} />
    <div className="grid gap-4 p-6 xl:grid-cols-[420px_1fr]">
      <div className="flex flex-col gap-4">
        {engine && <NewTask engine={engine} onCreated={t => { tasks.reload(); setSelected(t.id) }} />}
        <Card title={`Runs (${list.length})`}>
          <ErrorNote error={tasks.error} />
          {list.length === 0 ? <Empty icon={<ListChecks />} title="No runs yet">{engine ? 'Start a research task above.' : 'Start one from Client Hunter, Lead Generator or Opportunity Radar.'}</Empty> :
            <ul className="-mx-2 flex max-h-[520px] flex-col overflow-y-auto">
              {list.map(t => <li key={t.id}>
                <button onClick={() => setSelected(t.id)} aria-current={selected === t.id}
                  className={`flex w-full flex-col gap-1 rounded-md px-2 py-2 text-left ${selected === t.id ? 'bg-primary/15' : 'hover:bg-raised'}`}>
                  <div className="flex items-center gap-2"><Badge tone={statusTone(t.status)}>{t.status}</Badge>
                    <span className="text-[12px] text-muted">{t.provider} · {label(t.engine)} · {ago(t.created_at)}</span></div>
                  <div className="line-clamp-2 text-[13px]">{t.objective}</div>
                  {t.status === 'succeeded' && t.stats?.received != null &&
                    <div className="text-[11px] text-muted">{t.stats.inserted} new · {t.stats.updated} known · {t.stats.rejected_by_agent ?? 0} rejected</div>}
                </button>
              </li>)}
            </ul>}
        </Card>
      </div>
      {selected ? <TaskDetail id={selected} onChange={tasks.reload} /> :
        <Card><Empty icon={<ListChecks />} title="Select a run">Logs, queries, access limitations and discovered leads appear here.</Empty></Card>}
    </div>
  </>
}

function NewTask({ engine, onCreated }: { engine: Engine; onCreated: (t: Task) => void }) {
  const agents = useFetch<Agent[]>('/api/agents')
  const usable = (agents.data ?? []).filter(a => a.installed)
  const [f, setF] = useState({ objective: META[engine].objective, provider: '', profile_scope: 'combined', sources: '', freshness_days: 60, timeout_s: 900 })
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  useEffect(() => setF(x => ({ ...x, objective: META[engine].objective })), [engine])
  useEffect(() => { if (!f.provider && usable.length) setF(x => ({ ...x, provider: usable.find(a => a.capabilities.web_research === 'yes')?.id ?? usable[0].id })) }, [usable.length]) // eslint-disable-line
  const chosen = usable.find(a => a.id === f.provider)

  async function submit(e: React.FormEvent) {
    e.preventDefault(); setBusy(true); setErr(null)
    try {
      const t = await api.post<Task>('/api/tasks', {
        objective: f.objective, engine, provider: f.provider, profile_scope: f.profile_scope, freshness_days: f.freshness_days,
        timeout_s: f.timeout_s, allowed_sources: f.sources.split(',').map(s => s.trim()).filter(Boolean),
      })
      onCreated(t)
    } catch (e) { setErr((e as Error).message) } finally { setBusy(false) }
  }

  return <Card title="New research task">
    <form onSubmit={submit} className="flex flex-col gap-3">
      <Field label="Objective"><textarea rows={4} value={f.objective} onChange={e => setF({ ...f, objective: e.target.value })} required minLength={3} /></Field>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Agent">
          <select value={f.provider} onChange={e => setF({ ...f, provider: e.target.value })} required>
            {usable.length === 0 && <option value="">No agent installed</option>}
            {usable.map(a => <option key={a.id} value={a.id}>{a.name}</option>)}
          </select>
        </Field>
        <Field label="Profile">
          <select value={f.profile_scope} onChange={e => setF({ ...f, profile_scope: e.target.value })}>
            <option value="combined">Combined</option><option value="personal">Personal</option><option value="agency">Agency</option>
          </select>
        </Field>
        <Field label="Freshness (days)"><input type="number" min={1} max={730} value={f.freshness_days} onChange={e => setF({ ...f, freshness_days: +e.target.value })} /></Field>
        <Field label="Time limit (s)"><input type="number" min={60} max={3600} value={f.timeout_s} onChange={e => setF({ ...f, timeout_s: +e.target.value })} /></Field>
      </div>
      <Field label="Restrict to sources (optional, comma-separated)" hint="e.g. Unity Discussions, Bluesky, TED. Empty = any permitted public source.">
        <input value={f.sources} onChange={e => setF({ ...f, sources: e.target.value })} />
      </Field>
      {chosen && chosen.capabilities.web_research !== 'yes' && <div className="flex gap-2 rounded-md border border-warn/40 bg-warn/10 p-2 text-[12px] text-warn">
        <AlertTriangle size={14} className="mt-0.5 shrink-0" />Web research for {chosen.name} is {chosen.capabilities.web_research}. Results may be limited to the model's own knowledge.</div>}
      <p className="text-[11px] text-muted">The task prompt (objective + your profile facts) is sent to the selected agent's cloud service. Your lead database is not.</p>
      <ErrorNote error={err} />
      <Button variant="primary" disabled={busy || !f.provider}><Play size={14} />{busy ? 'Starting…' : 'Run research'}</Button>
    </form>
  </Card>
}

function TaskDetail({ id, onChange }: { id: string; onChange: () => void }) {
  const task = useFetch<Task>(`/api/tasks/${id}`)
  const [events, setEvents] = useState<TaskEvent[]>([])
  const [err, setErr] = useState<string | null>(null)
  const logRef = useRef<HTMLDivElement>(null)
  const t = task.data

  useEffect(() => { setEvents([]) }, [id])
  useEffect(() => {
    if (!t) return
    setEvents(t.events ?? [])
    if (!ACTIVE.includes(t.status)) return
    const last = t.events?.at(-1)?.id ?? 0
    const es = new EventSource(`/api/tasks/${id}/stream?after=${last}`)
    es.onmessage = m => setEvents(ev => [...ev, JSON.parse(m.data)])
    es.addEventListener('done', () => { es.close(); task.reload(); onChange() })
    es.onerror = () => es.close()
    return () => es.close()
  }, [t?.id, t?.status]) // eslint-disable-line
  useEffect(() => { logRef.current?.scrollTo(0, logRef.current.scrollHeight) }, [events.length])

  if (task.error) return <ErrorNote error={task.error} />
  if (!t) return <Card><div className="text-muted">Loading…</div></Card>
  const s = t.stats ?? {}
  const act = async (path: string) => {
    setErr(null)
    try { const r = await api.post<Task>(`/api/tasks/${id}/${path}`); if (path === 'retry') go('tasks', r.id); task.reload(); onChange() } catch (e) { setErr((e as Error).message) }
  }

  return <div className="flex min-w-0 flex-col gap-4">
    <Card title={<span className="font-mono normal-case">{t.id}</span>} actions={<div className="flex gap-2">
      {ACTIVE.includes(t.status) && <Button variant="danger" onClick={() => act('cancel')}><Square size={13} />Cancel</Button>}
      {!ACTIVE.includes(t.status) && t.engine !== 'import' && <Button onClick={() => act('retry')}><RotateCcw size={13} />Retry</Button>}
    </div>}>
      <div className="flex flex-wrap items-center gap-2 text-[13px]">
        <Badge tone={statusTone(t.status)}>{t.status}</Badge><Badge>{t.provider}</Badge><Badge>{label(t.engine)}</Badge>
        <span className="text-muted">created {ago(t.created_at)}{s.duration_s != null && ` · ran ${s.duration_s}s`}{t.pid && ` · pid ${t.pid}`}</span>
      </div>
      <p className="mt-3 text-[13px]">{t.objective}</p>
      {t.failure_reason && <div className="mt-3"><ErrorNote error={t.failure_reason} /></div>}
      <ErrorNote error={err} />
    </Card>

    <Card title="Process log">
      <div ref={logRef} className="max-h-60 overflow-y-auto rounded-md bg-bg p-3 font-mono text-[12px] leading-relaxed">
        {events.length === 0 ? <span className="text-muted">No events.</span> : events.map(e =>
          <div key={e.id} className={e.level === 'error' ? 'text-bad' : e.level === 'warn' ? 'text-warn' : ''}>
            <span className="text-muted">{new Date(e.ts).toLocaleTimeString([], { hour12: false })}</span> {e.message}</div>)}
        {ACTIVE.includes(t.status) && <div className="animate-pulse text-accent">● waiting for agent…</div>}
      </div>
    </Card>

    {t.status === 'succeeded' && <>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title={`Leads from this run (${t.leads?.length ?? 0})`}>
          {t.leads?.length ? <ul className="flex flex-col gap-1">{t.leads.map(l => <li key={l.id}>
            <a href={`#/leads/${l.id}`} className="flex items-center gap-2 rounded px-1 py-1 hover:bg-raised"><Badge tone="accent">{l.score}</Badge><span className="truncate">{l.title}</span></a></li>)}</ul>
            : <p className="text-[13px] text-muted">No opportunity met the rules. That is a valid result — check access limitations and rejections.</p>}
        </Card>
        <Card title={`Access limitations (${s.access_limitations?.length ?? 0})`}>
          {s.access_limitations?.length ? <ul className="flex list-disc flex-col gap-1.5 pl-4 text-[13px]">{s.access_limitations.map((a: string, i: number) => <li key={i}>{a}</li>)}</ul>
            : <p className="text-[13px] text-muted">None reported.</p>}
        </Card>
      </div>
      <Card title={`Rejected by agent (${t.rejections?.length ?? 0})`}>
        {t.rejections?.length ? <ul className="flex flex-col gap-1.5 text-[13px]">{t.rejections.map((r, i) => <li key={i} className="flex gap-2">
          <Ban size={14} className="mt-0.5 shrink-0 text-bad" /><span>{r.reason}{r.source_url && <> — <a className="text-accent underline break-all" href={r.source_url} target="_blank" rel="noreferrer noopener">{r.source_url}</a></>}</span></li>)}</ul>
          : <p className="text-[13px] text-muted">None.</p>}
      </Card>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title={`Queries executed (${s.queries?.length ?? 0})`}><ul className="flex flex-col gap-1 font-mono text-[12px]">{(s.queries ?? []).map((q: string, i: number) => <li key={i}>{q}</li>)}</ul></Card>
        <Card title="Sources searched"><ul className="flex flex-col gap-1 text-[13px]">{(s.sources_searched ?? []).map((q: string, i: number) => <li key={i}>{q}</li>)}</ul></Card>
      </div>
      {s.notes && <Card title="Agent notes"><p className="whitespace-pre-wrap text-[13px]">{s.notes}</p></Card>}
      {s.usage && <Card title="Usage reported by agent"><pre className="overflow-x-auto text-[12px] text-muted">{JSON.stringify(s.usage, null, 2)}</pre></Card>}
    </>}
  </div>
}
