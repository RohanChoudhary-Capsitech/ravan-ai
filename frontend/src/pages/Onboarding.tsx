import { useEffect, useState } from 'react'
import { ArrowLeft, ArrowRight, Briefcase, Building2, Check, User, Users } from 'lucide-react'
import { api, type AppSettings, type Profile } from '../lib/api'
import { ErrorNote } from '../components/ui'

const SERVICES = ['Game development', 'Mobile game development', 'PC game development', 'HTML5 and web games', 'Game porting',
  'Gamification', 'Unity development', 'Godot development', 'Game prototypes', 'Game maintenance and optimization',
  'Co-development', 'Staff augmentation', 'White-label development partnerships',
  'Web development', 'Mobile app development', 'AI automation']
const DEFAULT_SERVICES = SERVICES.slice(0, 13)
const AGENCY_ONLY = ['Co-development', 'Staff augmentation', 'White-label development partnerships']
const CLIENTS = ['Game studios and publishers', 'EdTech companies', 'Marketing and creative agencies', 'Software agencies',
  'Corporate training companies', 'Brands wanting games or playable ads', 'Government and public sector (tenders)', 'Startups']
const MODES = [
  { id: 'personal', icon: User, title: 'Personal projects', desc: 'Work you deliver yourself.' },
  { id: 'agency', icon: Building2, title: 'Agency projects', desc: 'Larger work delivered with a team.' },
  { id: 'both', icon: Users, title: 'Both', desc: 'Show me everything and tell me which suits which.' },
] as const

export default function Onboarding({ onDone }: { onDone: (s: AppSettings) => void }) {
  const [step, setStep] = useState(0)
  const [services, setServices] = useState<string[]>(DEFAULT_SERVICES)
  const [other, setOther] = useState('')
  const [clients, setClients] = useState<string[]>([])
  const [countries, setCountries] = useState('')
  const [mode, setMode] = useState<AppSettings['work_mode']>('both')
  const [err, setErr] = useState<string | null>(null)
  const [existing, setExisting] = useState<{ personal: Profile; agency: Profile } | null>(null)

  useEffect(() => {
    Promise.all([api.get<{ data: Profile }>('/api/profiles/personal'), api.get<{ data: Profile }>('/api/profiles/agency')])
      .then(([p, a]) => {
        setExisting({ personal: p.data, agency: a.data })
        const known = [...new Set([...p.data.services, ...a.data.services])]
        if (known.length) setServices(known)
        if (p.data.target_industries.length) setClients(p.data.target_industries)
        if (p.data.target_countries.length) setCountries(p.data.target_countries.join(', '))
      }).catch(() => { /* fresh install: defaults */ })
  }, [])

  const toggle = (list: string[], set: (v: string[]) => void, v: string) => set(list.includes(v) ? list.filter(x => x !== v) : [...list, v])

  async function finish(skip = false) {
    setErr(null)
    try {
      if (!skip) {
        const all = [...services, ...other.split(',').map(s => s.trim()).filter(Boolean)]
        const common = { target_industries: clients, target_countries: countries.split(',').map(s => s.trim()).filter(Boolean) }
        await api.put('/api/profiles/personal', { ...existing?.personal, ...common, services: all.filter(s => !AGENCY_ONLY.includes(s)) })
        await api.put('/api/profiles/agency', { ...existing?.agency, ...common, services: all })
      }
      onDone(await api.put<AppSettings>('/api/settings', { work_mode: skip ? 'both' : mode, onboarded: true }))
    } catch (e) { setErr((e as Error).message) }
  }

  const steps = [
    { title: 'What services do you provide?', hint: 'Pick everything you would like to be hired for. You can change this later in Business Profile.', body:
      <div><div className="flex flex-wrap gap-2">{SERVICES.map(s => <Chip key={s} on={services.includes(s)} onClick={() => toggle(services, setServices, s)}>{s}</Chip>)}</div>
        <input className="mt-4 w-full" placeholder="Anything else? (comma-separated, optional)" value={other} onChange={e => setOther(e.target.value)} /></div> },
    { title: 'What kind of clients do you want?', hint: 'Optional. Leave empty to search broadly.', body:
      <div><div className="flex flex-wrap gap-2">{CLIENTS.map(s => <Chip key={s} on={clients.includes(s)} onClick={() => toggle(clients, setClients, s)}>{s}</Chip>)}</div>
        <input className="mt-4 w-full" placeholder="Preferred countries (optional, e.g. UK, Germany, USA)" value={countries} onChange={e => setCountries(e.target.value)} /></div> },
    { title: 'What kind of work do you take on?', hint: 'RAVAN will tell you whether each opportunity suits you personally, your agency, or both.', body:
      <div className="grid gap-3 sm:grid-cols-3">{MODES.map(m => <button key={m.id} onClick={() => setMode(m.id)} aria-pressed={mode === m.id}
        className={`flex flex-col items-start gap-1 rounded-xl border p-4 text-left ${mode === m.id ? 'border-primary bg-primary/10 ring-1 ring-primary' : 'border-line hover:border-primary/60'}`}>
        <m.icon size={20} className="text-accent" /><span className="font-semibold">{m.title}</span><span className="text-[12px] text-muted">{m.desc}</span></button>)}</div> },
    { title: 'You are ready to find clients', hint: 'Your AI research team will search the web and bring back opportunities with the original source, so you can check them yourself. Nothing is ever sent to clients without you.', body:
      <ul className="flex flex-col gap-2 text-[13px]">
        <li className="flex gap-2"><Check size={16} className="text-ok" />{services.length + other.split(',').filter(s => s.trim()).length} services selected</li>
        <li className="flex gap-2"><Check size={16} className="text-ok" />{clients.length ? `${clients.length} client types` : 'Searching all client types'}</li>
        <li className="flex gap-2"><Check size={16} className="text-ok" />{MODES.find(m => m.id === mode)?.title}</li>
      </ul> },
  ]
  const s = steps[step]

  return <div className="flex min-h-full items-center justify-center bg-gradient-to-br from-primary/20 via-bg to-bg p-6">
    <div className="w-full max-w-2xl rounded-2xl border border-line bg-surface p-8 shadow-2xl">
      <div className="flex items-center gap-2.5"><img src="/ravan.svg" alt="" className="h-8 w-8" />
        <div className="font-bold tracking-[0.18em]">RAVAN<span className="text-accent"> AI</span></div>
        <span className="ml-auto text-[12px] text-muted">Step {step + 1} of {steps.length}</span></div>
      {step === 0 && <p className="mt-5 text-[14px] text-muted"><Briefcase size={15} className="mr-1 inline text-accent" />RAVAN AI finds businesses that need your services, explains why each one is worth contacting, and helps you track them to a signed project. First, three quick questions.</p>}
      <h1 className="mt-5 text-xl font-semibold">{s.title}</h1>
      <p className="mt-1 mb-5 text-[13px] text-muted">{s.hint}</p>
      {s.body}
      <ErrorNote error={err} />
      <div className="mt-8 flex items-center justify-between">
        <div className="flex gap-2">
          {step > 0 && <button onClick={() => setStep(step - 1)} className="inline-flex items-center gap-1 rounded-md px-3 py-2 text-[13px] text-muted hover:bg-raised"><ArrowLeft size={14} />Back</button>}
          <button onClick={() => finish(true)} className="rounded-md px-3 py-2 text-[13px] text-muted hover:bg-raised">Skip setup</button>
        </div>
        {step < steps.length - 1
          ? <button onClick={() => setStep(step + 1)} disabled={step === 0 && services.length === 0 && !other.trim()} className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 font-medium text-white hover:brightness-110 disabled:opacity-50">Continue<ArrowRight size={15} /></button>
          : <button onClick={() => finish()} className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-5 py-2.5 font-semibold text-white shadow-lg shadow-primary/30 hover:brightness-110">Start finding clients<ArrowRight size={15} /></button>}
      </div>
    </div>
  </div>
}

const Chip = ({ on, onClick, children }: { on: boolean; onClick: () => void; children: React.ReactNode }) =>
  <button onClick={onClick} aria-pressed={on} className={`inline-flex items-center gap-1 rounded-full border px-3 py-1.5 text-[13px] ${on ? 'border-primary bg-primary/20 text-text' : 'border-line text-muted hover:border-primary/60'}`}>
    {on && <Check size={13} className="text-accent" />}{children}</button>
