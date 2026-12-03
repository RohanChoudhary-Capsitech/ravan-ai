import { useState } from 'react'
import { AlertTriangle, CheckCircle2, Gauge, XCircle } from 'lucide-react'
import { AGENT_SHORT } from '../lib/terms'
import { Empty, ErrorNote, ago, useFetch } from '../components/ui'
import { PageHeader } from '../App'

type Day = { day: string; succeeded: number; limit_stopped: number; other_failed: number }
interface AgentUsage {
  provider: string; searches: number; succeeded: number; limit_stopped: number; other_failed: number
  minutes: number; avg_finished_minutes: number | null; turns: number; api_equivalent_usd: number; tokens_in: number; tokens_out: number
  last_success_at: string | null; last_limit_at: string | null; last_limit_message: string | null
  probably_limited_now: boolean; daily: Day[]
}

// outcome = state, so status colours, each with an icon and a label (never colour alone)
const OUTCOMES = [
  { key: 'succeeded', label: 'Finished', bar: 'bg-ok', icon: CheckCircle2, tone: 'text-ok' },
  { key: 'limit_stopped', label: 'Stopped by usage limit', bar: 'bg-warn', icon: AlertTriangle, tone: 'text-warn' },
  { key: 'other_failed', label: 'Other problem', bar: 'bg-muted/50', icon: XCircle, tone: 'text-muted' },
] as const

const num = (n: number) => n.toLocaleString()
const shortDay = (d: string) => new Date(d + 'T12:00').toLocaleDateString(undefined, { day: 'numeric', month: 'short' })

export default function Usage() {
  const [days, setDays] = useState(7)
  const { data, error } = useFetch<{ agents: AgentUsage[] }>(`/api/usage?days=${days}`, [days])
  const agents = data?.agents ?? []
  return <div className="mx-auto max-w-6xl pb-10">
    <PageHeader title="AI Usage" subtitle="How much each AI researcher worked for you, and when it ran into its plan's usage limit. Built only from RAVAN's own records."
      actions={<select aria-label="Period" value={days} onChange={e => setDays(+e.target.value)}>
        <option value={7}>Last 7 days</option><option value={30}>Last 30 days</option><option value={0}>All time</option></select>} />
    <div className="flex flex-col gap-5 px-8">
      <ErrorNote error={error} />
      {data && agents.length === 0 && <Empty icon={<Gauge size={28} />} title="No searches in this period">Run one on the <a className="text-accent underline" href="#/find">Find Clients</a> page.</Empty>}
      <Advice agents={agents} />
      <div className="grid gap-5 lg:grid-cols-2">{agents.map(a => <AgentCard key={a.provider} a={a} days={days} />)}</div>
      {agents.length > 0 && <p className="text-[12px] text-muted">RAVAN can't see how much of your Claude or ChatGPT plan is left; that is shown only in their own apps. It counts its own searches and notices when one stops because of the limit. "API price" is what the same work would cost on the pay-per-use API; your subscription is not charged extra.</p>}
    </div>
  </div>
}

function Advice({ agents }: { agents: AgentUsage[] }) {
  const tips: string[] = []
  for (const a of agents) {
    const name = AGENT_SHORT[a.provider] ?? a.provider
    if (a.probably_limited_now) tips.push(`${name} is probably at its usage limit right now${a.last_limit_message ? ` (it said: ${a.last_limit_message})` : ''}. Searches started now will use the other researchers.`)
    else if (a.searches >= 4 && a.limit_stopped / a.searches >= 0.3) {
      const other = agents.find(b => b.provider !== a.provider && b.searches > 0 && b.limit_stopped / b.searches < 0.1)
      tips.push(`${name} stopped at its usage limit in ${a.limit_stopped} of ${a.searches} searches.${other ? ` Run big searches with ${AGENT_SHORT[other.provider] ?? other.provider}, or pause ${name} in Business Profile.` : ' Space your searches out more.'}`)
    }
  }
  if (!tips.length) return null
  return <div role="note" className="flex flex-col gap-1 rounded-xl border border-warn/40 bg-warn/10 px-4 py-3 text-[13px]">
    {tips.map(t => <p key={t} className="flex gap-2"><AlertTriangle size={15} className="mt-0.5 shrink-0 text-warn" />{t}</p>)}
  </div>
}

function AgentCard({ a, days }: { a: AgentUsage; days: number }) {
  const name = AGENT_SHORT[a.provider] ?? a.provider
  const facts: [string, string][] = [
    ['Searches', num(a.searches)],
    ['Time spent', a.minutes >= 60 ? `${(a.minutes / 60).toFixed(1)} h` : `${Math.round(a.minutes)} min`],
    ['Average finished search', a.avg_finished_minutes != null ? `${a.avg_finished_minutes} min` : '—'],
  ]
  if (a.turns) facts.push(['Steps taken', num(a.turns)])
  if (a.api_equivalent_usd) facts.push(['API price of this work', `$${a.api_equivalent_usd.toFixed(2)}`])
  if (a.tokens_in) facts.push(['Text read / written', `${num(a.tokens_in)} / ${num(a.tokens_out)} tokens`])
  return <section aria-label={`${name} usage`} className="flex flex-col gap-4 rounded-2xl border border-line bg-surface p-5">
    <header className="flex flex-wrap items-center justify-between gap-2">
      <h2 className="text-[15px] font-semibold">{name}</h2>
      {a.probably_limited_now
        ? <span className="inline-flex items-center gap-1 rounded-full bg-warn/15 px-2.5 py-0.5 text-[12px] text-warn"><AlertTriangle size={13} />Probably at its limit</span>
        : <span className="inline-flex items-center gap-1 rounded-full bg-ok/15 px-2.5 py-0.5 text-[12px] text-ok"><CheckCircle2 size={13} />Available</span>}
    </header>
    <ul className="grid grid-cols-3 gap-2 text-[13px]">{OUTCOMES.map(o => <li key={o.key} className="rounded-lg bg-raised px-3 py-2">
      <div className={`flex items-center gap-1 text-[11px] ${o.tone}`}><o.icon size={12} />{o.label}</div>
      <div className="text-lg font-semibold">{num(a[o.key])}</div></li>)}</ul>
    <dl className="grid grid-cols-2 gap-x-4 gap-y-1 text-[13px]">{facts.map(([k, v]) => <div key={k} className="contents">
      <dt className="text-muted">{k}</dt><dd className="text-right">{v}</dd></div>)}</dl>
    <DailyBars daily={withEmptyDays(a.daily, days)} name={name} />
    <p className="text-[12px] text-muted">Last finished search: {ago(a.last_success_at)}{a.last_limit_at && <> · Last stopped by the limit: {ago(a.last_limit_at)}{a.last_limit_message && <> ({a.last_limit_message})</>}</>}</p>
  </section>
}

// 'Last 7 days' shows all 7 days, including days with no searches
function withEmptyDays(daily: Day[], days: number): Day[] {
  if (!days || days > 31) return daily
  const byDay = new Map(daily.map(d => [d.day, d]))
  return Array.from({ length: days }, (_, i) => {
    const t = new Date(); t.setDate(t.getDate() - (days - 1 - i))
    const key = `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, '0')}-${String(t.getDate()).padStart(2, '0')}`
    return byDay.get(key) ?? { day: key, succeeded: 0, limit_stopped: 0, other_failed: 0 }
  })
}

function DailyBars({ daily, name }: { daily: Day[]; name: string }) {
  if (!daily.length) return null
  const total = (d: Day) => d.succeeded + d.limit_stopped + d.other_failed
  const max = Math.max(1, ...daily.map(total))
  return <figure className="flex flex-col gap-2">
    <figcaption className="text-[12px] font-medium text-muted">Searches per day</figcaption>
    <div className="flex h-28 items-end gap-1.5 border-b border-line" role="img" aria-label={`${name}: searches per day, ${daily.map(d => `${shortDay(d.day)} ${d.succeeded} finished, ${d.limit_stopped} stopped by limit, ${d.other_failed} other problems`).join('; ')}`}>
      {daily.map(d => <div key={d.day} className="flex h-full min-w-3 flex-1 flex-col justify-end gap-[2px]"
        title={`${shortDay(d.day)}: ${d.succeeded} finished, ${d.limit_stopped} stopped by limit, ${d.other_failed} other problems`}>
        {[...OUTCOMES].reverse().map(o => d[o.key] > 0 && <div key={o.key} className={`${o.bar} first:rounded-t-[4px]`} style={{ height: `${(d[o.key] / max) * 100}%` }} />)}
      </div>)}
    </div>
    <div className="flex justify-between text-[11px] text-muted"><span>{shortDay(daily[0].day)}</span>{daily.length > 1 && <span>{shortDay(daily[daily.length - 1].day)}</span>}</div>
    <ul className="flex flex-wrap gap-3 text-[11px] text-muted">{OUTCOMES.map(o => <li key={o.key} className="inline-flex items-center gap-1">
      <span className={`inline-block h-2.5 w-2.5 rounded-sm ${o.bar}`} /><o.icon size={11} className={o.tone} />{o.label}</li>)}</ul>
  </figure>
}
