import { useEffect, useState } from 'react'
import { DatabaseBackup, RotateCcw, Save, Upload } from 'lucide-react'
import { api, type Agent, type AppSettings, type Profile } from '../lib/api'
import { Button, Card, ErrorNote, Field, useFetch } from '../components/ui'
import { PageHeader } from '../App'
import { AGENT_SHORT } from '../lib/terms'

const LISTS: [keyof Profile, string, string][] = [
  ['services', 'Services you offer', 'One per line, e.g. Game porting'],
  ['technologies', 'Tools and technologies', 'e.g. Unity, Godot'],
  ['skills', 'Skills', ''],
  ['portfolio', 'Portfolio links and past projects', 'Used in outreach messages. One per line.'],
  ['target_industries', 'Clients you want', 'e.g. EdTech companies'],
  ['target_countries', 'Preferred countries', 'Leave empty for anywhere'],
  ['excluded', 'Work you do not want', 'e.g. unpaid work, gambling'],
]
const TEXTS: [keyof Profile, string, string][] = [
  ['display_name', 'Name used in messages', 'Your name or studio name'],
  ['summary', 'One-line description', ''],
  ['capacity', 'Capacity', 'e.g. 1 project at a time / team of 5'],
  ['availability', 'Availability', 'e.g. from January'],
  ['min_budget', 'Minimum project budget', 'Leave empty if undecided'],
  ['outreach_style', 'Message style', 'e.g. short and friendly'],
]

export default function SettingsPage({ settings, onSettings, importOnly }: { settings?: AppSettings; onSettings?: (s: AppSettings) => void; importOnly?: boolean }) {
  if (importOnly) return <>
    <PageHeader title="Import Reports" subtitle="Advanced: load results produced outside RAVAN (for example by an agent's own scheduled task)." />
    <div className="px-8"><ImportCard /></div>
  </>
  return <div className="mx-auto max-w-6xl pb-10">
    <PageHeader title="Business Profile" subtitle="The facts your AI research team uses to judge whether a client suits you, and to write messages. Leave anything you're unsure of empty; it is treated as unknown, never guessed." />
    <div className="flex flex-col gap-5 px-8">
      {settings && onSettings && <WorkMode settings={settings} onSettings={onSettings} />}
      <div className="grid gap-5 xl:grid-cols-2">
        <ProfileForm id="personal" title="You (personal projects)" />
        <ProfileForm id="agency" title="Your agency (team projects)" />
      </div>
      <BackupCard />
    </div>
  </div>
}

function WorkMode({ settings, onSettings }: { settings: AppSettings; onSettings: (s: AppSettings) => void }) {
  const agents = useFetch<Agent[]>('/api/agents')
  const save = async (s: AppSettings) => onSettings(await api.put<AppSettings>('/api/settings', s))
  return <Card title="What kind of work you take on" actions={<Button variant="ghost" onClick={() => save({ ...settings, onboarded: false })}><RotateCcw size={13} />Run setup again</Button>}>
    <div role="radiogroup" className="flex flex-wrap gap-2">
      {([['personal', 'Personal projects'], ['agency', 'Agency projects'], ['both', 'Both']] as const).map(([v, l]) =>
        <button key={v} role="radio" aria-checked={settings.work_mode === v} onClick={() => save({ ...settings, work_mode: v })}
          className={`rounded-full border px-4 py-1.5 text-[13px] ${settings.work_mode === v ? 'border-primary bg-primary text-white' : 'border-line hover:border-primary/60'}`}>{l}</button>)}
    </div>
    <label className="mt-4 flex items-start gap-2 text-[13px]">
      <input type="checkbox" className="mt-0.5" checked={!!settings.allow_rev_share} onChange={e => save({ ...settings, allow_rev_share: e.target.checked })} />
      <span>Also show revenue-share projects<span className="block text-[12px] text-muted">Off: projects that only pay a share of future revenue are excluded. On: they are shown with a warning that payment is not guaranteed. Applies to campaign searches such as Mobile Gaming Clients.</span></span>
    </label>
    <fieldset className="mt-4 text-[13px]">
      <legend className="font-medium">AI researchers RAVAN may use</legend>
      <p className="text-[12px] text-muted">Untick one to pause it, for example to keep a personal subscription free. Paused researchers never start, not even for repeating searches or second opinions.</p>
      <ul className="mt-2 flex flex-col gap-2">{Object.entries(AGENT_SHORT).filter(([k]) => ['claude', 'codex', 'antigravity'].includes(k)).map(([k, label]) => {
        const paused = settings.paused_agents ?? []
        return <li key={k} className="flex flex-wrap items-center gap-x-4 gap-y-1">
          <label className="flex w-40 items-center gap-2"><input type="checkbox" checked={!paused.includes(k)}
            onChange={e => save({ ...settings, paused_agents: e.target.checked ? paused.filter(x => x !== k) : [...paused, k] })} />Use {label}</label>
          <SignInState loaded={!!agents.data} agent={agents.data?.find(a => a.id === k)} label={label} onDone={() => agents.reload()} />
          {agents.data?.find(a => a.id === k)?.capabilities.checks_only && <span className="basis-full pl-6 text-[12px] text-muted">Double-checks clients the others found (a search takes it about 10 minutes, so it only searches when no other researcher is ready).</span>}
        </li>
      })}</ul>
    </fieldset>
  </Card>
}

function ProfileForm({ id, title }: { id: 'personal' | 'agency'; title: string }) {
  const p = useFetch<{ data: Profile; updated_at: string | null }>(`/api/profiles/${id}`)
  const [form, setForm] = useState<Record<string, string>>({})
  const [msg, setMsg] = useState<string | null>(null)
  const [err, setErr] = useState<string | null>(null)
  useEffect(() => {
    if (!p.data) return
    const d = p.data.data
    setForm(Object.fromEntries([...TEXTS.map(([k]) => [k, d[k] as string]), ...LISTS.map(([k]) => [k, (d[k] as string[]).join('\n')])]))
  }, [p.data])

  async function save() {
    setErr(null); setMsg(null)
    const body = Object.fromEntries([...TEXTS.map(([k]) => [k, form[k] ?? '']),
      ...LISTS.map(([k]) => [k, (form[k] ?? '').split('\n').map(s => s.trim()).filter(Boolean)])])
    try { await api.put(`/api/profiles/${id}`, body); setMsg('Saved'); p.reload() } catch (e) { setErr((e as Error).message) }
  }

  return <Card title={title} actions={<Button variant="primary" onClick={save}><Save size={13} />Save</Button>}>
    <div className="grid gap-3 sm:grid-cols-2">
      {TEXTS.map(([k, label, ph]) => <Field key={k} label={label}>
        {k === 'summary' || k === 'outreach_style' ? <textarea rows={2} placeholder={ph} value={form[k] ?? ''} onChange={e => setForm({ ...form, [k]: e.target.value })} />
          : <input placeholder={ph} value={form[k] ?? ''} onChange={e => setForm({ ...form, [k]: e.target.value })} />}
      </Field>)}
      {LISTS.map(([k, label, ph]) => <Field key={k} label={label} hint={ph}>
        <textarea rows={3} value={form[k] ?? ''} onChange={e => setForm({ ...form, [k]: e.target.value })} />
      </Field>)}
    </div>
    {msg && <p className="mt-2 text-[12px] text-ok">{msg}</p>}<ErrorNote error={err} />
  </Card>
}

type Backup = { name: string; created_at: string | null; reason: string; size_bytes: number; counts: Record<string, number> | null }

function BackupCard() {
  const list = useFetch<Backup[]>('/api/backups')
  const [busy, setBusy] = useState<string | null>(null)
  const [msg, setMsg] = useState<string | null>(null)
  const [err, setErr] = useState<string | null>(null)
  async function run(key: string, fn: () => Promise<string>) {
    setBusy(key); setErr(null); setMsg(null)
    try { setMsg(await fn()); list.reload() } catch (e) { setErr((e as Error).message) } finally { setBusy(null) }
  }
  const backupNow = () => run('new', async () => { await api.post('/api/backups'); return 'Backup saved.' })
  const restore = (b: Backup) => {
    if (!confirm(`Go back to the backup from ${when(b)}?

Everything changed since then will be replaced. A backup of how things are right now is made first, so you can undo this.`)) return
    run(b.name, async () => { await api.post(`/api/backups/${b.name}/restore`); return 'Restored. A backup of your data from just before the restore was saved, so you can undo it. Reload the page to see the restored data.' })
  }
  return <Card title="Backups" actions={<Button variant="primary" disabled={busy !== null} onClick={backupNow}><DatabaseBackup size={13} />{busy === 'new' ? 'Saving…' : 'Back up now'}</Button>}>
    <p className="mb-3 text-[13px] text-muted">A copy of all your clients, notes and searches is saved automatically once a day when RAVAN starts, and before every restore. The newest 10 are kept, on this computer only (data/backups).</p>
    <ErrorNote error={list.error ?? err} />
    {msg && <p className="mb-2 text-[13px] text-ok">{msg}</p>}
    {list.data?.length === 0 && <p className="text-[13px] text-muted">No backups yet.</p>}
    <ul className="divide-y divide-line text-[13px]">{list.data?.map(b => <li key={b.name} className="flex flex-wrap items-center justify-between gap-2 py-2">
      <div><div className="font-medium">{when(b)}</div>
        <div className="text-[12px] text-muted">{REASON[b.reason] ?? b.reason}{b.counts && ` · ${b.counts.leads} clients, ${b.counts.notes} notes`} · {(b.size_bytes / 1024).toFixed(0)} KB</div></div>
      <Button disabled={busy !== null} onClick={() => restore(b)}><RotateCcw size={13} />{busy === b.name ? 'Restoring…' : 'Restore'}</Button>
    </li>)}</ul>
  </Card>
}
const REASON: Record<string, string> = { manual: 'Made by you', 'daily automatic': 'Daily automatic', 'before restore': 'Saved before a restore' }
const when = (b: Backup) => b.created_at ? new Date(b.created_at).toLocaleString() : b.name

function ImportCard() {
  const [text, setText] = useState('')
  const [res, setRes] = useState<string | null>(null)
  const [err, setErr] = useState<string | null>(null)
  async function run(raw: string) {
    setErr(null); setRes(null)
    try {
      const r = await api.post<Record<string, unknown>>('/api/import', JSON.parse(raw))
      setRes(`Imported: ${r.inserted} new, ${r.updated} already known, ${r.duplicate_candidates} duplicate candidates, ${r.rejected_by_agent} rejections (task ${r.task_id}).`)
    } catch (e) { setErr((e as Error).message) }
  }
  return <Card title="Import a report">
    <p className="mb-3 text-[13px] text-muted">Accepts a RAVAN report (ravan.report.v1, the same JSON the agents return) or a Global Lead Report Standard v1.0 file such as COMMUNITY_LEADS.json. Re-importing the same file never creates duplicates.</p>
    <div className="flex flex-col gap-2">
      <label className="inline-flex w-fit cursor-pointer items-center gap-1.5 rounded-md border border-line bg-raised px-3 py-1.5 text-[13px] hover:border-primary">
        <Upload size={13} />Choose JSON file<input type="file" accept=".json,application/json" className="sr-only" onChange={async e => { const f = e.target.files?.[0]; if (f) run(await f.text()) }} />
      </label>
      <textarea rows={5} placeholder="…or paste JSON here" value={text} onChange={e => setText(e.target.value)} className="font-mono text-[12px]" />
      <Button onClick={() => run(text)} disabled={!text.trim()} className="w-fit">Import pasted JSON</Button>
      {res && <p className="text-[13px] text-ok">{res}</p>}<ErrorNote error={err} />
    </div>
  </Card>
}

// Sign-in uses the tool's OWN login (it opens the provider's page); RAVAN never sees a password or token.
function SignInState({ loaded, agent, label, onDone }: { loaded: boolean; agent?: Agent; label: string; onDone: () => void }) {
  const [msg, setMsg] = useState<string | null>(null)
  if (!loaded) return <span className="text-[12px] text-muted">Checking…</span>
  if (!agent?.installed) return <span className="text-[12px] text-muted">Not installed on this computer</span>
  if (agent.authenticated) return <span className="text-[12px] text-ok">Signed in</span>
  const start = async () => {
    try {
      const r = await api.post<{ command: string }>(`/api/agents/${agent.id}/login`, { confirm: true })
      setMsg(`A window opened running "${r.command}". Finish signing in in your browser, then press Check again.`)
    } catch (e) { setMsg((e as Error).message) }
  }
  const check = async () => { await api.get(`/api/agents?refresh=true`); setMsg(null); onDone() }
  return <span className="flex flex-wrap items-center gap-2 text-[12px]">
    <span className={agent.authenticated === false ? 'text-warn' : 'text-muted'}>
      {agent.authenticated === false ? 'Not signed in' : "RAVAN can't check its sign-in"}</span>
    <Button onClick={start} aria-label={`Sign in to ${label}`}>Sign in</Button>
    {msg && <><span className="text-muted">{msg}</span><Button variant="ghost" onClick={check}>Check again</Button></>}
  </span>
}
