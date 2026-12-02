import { useState } from 'react'
import { Bot, RefreshCw } from 'lucide-react'
import { api, type Agent } from '../lib/api'
import { Badge, Button, Card, ErrorNote, ago, statusTone, useFetch } from '../components/ui'
import { PageHeader } from '../App'

export default function Agents() {
  const agents = useFetch<Agent[]>('/api/agents')
  const [busy, setBusy] = useState(false)
  const refresh = async () => { setBusy(true); try { agents.setData(await api.get<Agent[]>('/api/agents?refresh=true')) } finally { setBusy(false) } }

  return <>
    <PageHeader title="AI Research Team" subtitle="Advanced: the AI researchers RAVAN uses. Checks below are live; they run each tool on this computer."
      actions={<Button onClick={refresh} disabled={busy}><RefreshCw size={13} className={busy ? 'animate-spin' : ''} />Re-check</Button>} />
    <div className="grid gap-4 p-6 lg:grid-cols-3">
      <ErrorNote error={agents.error} />
      {agents.loading && !agents.data && <p className="text-muted">Checking installed agents…</p>}
      {agents.data?.map(a => <Card key={a.id} title={<span className="flex items-center gap-2 normal-case"><Bot size={15} className="text-accent" />{a.name}</span>}>
        <dl className="grid grid-cols-[120px_1fr] gap-x-3 gap-y-2 text-[13px]">
          <dt className="text-muted">Installed</dt><dd>{a.installed ? <Badge tone="ok">yes</Badge> : <Badge tone="bad">not found</Badge>}</dd>
          <dt className="text-muted">Executable</dt><dd className="font-mono text-[11px] break-all">{a.executable ?? '—'}</dd>
          <dt className="text-muted">Version</dt><dd>{a.version ?? '—'}</dd>
          <dt className="text-muted">Auth</dt><dd>{a.authenticated === true ? <Badge tone="ok">signed in</Badge> : a.authenticated === false ? <Badge tone="bad">not signed in</Badge> : <Badge>unchecked</Badge>}
            {a.auth_detail && <div className="mt-1 text-[11px] text-muted">{a.auth_detail}</div>}</dd>
          <dt className="text-muted">Web research</dt><dd><Badge tone={a.capabilities.web_research === 'yes' ? 'ok' : 'warn'}>{a.capabilities.web_research}</Badge></dd>
          <dt className="text-muted">Structured output</dt><dd>{a.capabilities.structured_output ? 'JSON schema' : 'no'}</dd>
          <dt className="text-muted">Last task</dt><dd>{a.last_task ? <a href={`#/tasks/${a.last_task.id}`}><Badge tone={statusTone(a.last_task.status)}>{a.last_task.status}</Badge> <span className="text-[11px] text-muted">{ago(a.last_task.finished_at)}</span></a> : 'none'}
            {a.last_task?.failure_reason && <div className="mt-1 line-clamp-3 text-[11px] text-bad">{a.last_task.failure_reason}</div>}</dd>
        </dl>
        <ul className="mt-3 flex list-disc flex-col gap-1 border-t border-line pt-3 pl-4 text-[12px] text-muted">{a.capabilities.notes.map(n => <li key={n}>{n}</li>)}</ul>
      </Card>)}
    </div>
    <p className="px-6 pb-6 text-[12px] text-muted">Execution modes available now: single agent, and parallel discovery by starting several tasks with different agents. Independent verification, benchmark and scheduled modes are on the roadmap (see docs/DEVELOPMENT_ROADMAP.md).</p>
  </>
}
