import { useEffect, useState } from 'react'
import { RotateCcw, Save, Upload } from 'lucide-react'
import { api, type AppSettings, type Profile } from '../lib/api'
import { Button, Card, ErrorNote, Field, useFetch } from '../components/ui'
import { PageHeader } from '../App'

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
    </div>
  </div>
}

function WorkMode({ settings, onSettings }: { settings: AppSettings; onSettings: (s: AppSettings) => void }) {
  const save = async (s: AppSettings) => onSettings(await api.put<AppSettings>('/api/settings', s))
  return <Card title="What kind of work you take on" actions={<Button variant="ghost" onClick={() => save({ ...settings, onboarded: false })}><RotateCcw size={13} />Run setup again</Button>}>
    <div role="radiogroup" className="flex flex-wrap gap-2">
      {([['personal', 'Personal projects'], ['agency', 'Agency projects'], ['both', 'Both']] as const).map(([v, l]) =>
        <button key={v} role="radio" aria-checked={settings.work_mode === v} onClick={() => save({ ...settings, work_mode: v })}
          className={`rounded-full border px-4 py-1.5 text-[13px] ${settings.work_mode === v ? 'border-primary bg-primary text-white' : 'border-line hover:border-primary/60'}`}>{l}</button>)}
    </div>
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
