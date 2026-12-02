import { AlarmClock, ArrowRight, Bell, Compass, Crosshair, Flame, Handshake, Lightbulb, Loader2, MessageSquare, RefreshCw, Search, Telescope, Trophy, Users, Wallet } from 'lucide-react'
import type { Action } from '../lib/api'
import { SEARCH_KIND, money, plainProblem } from '../lib/terms'
import { ErrorNote, ago, useFetch } from '../components/ui'
import { SearchCard, useSearches } from '../components/search'
import { CampaignPanel } from '../components/campaign'
import { href } from '../App'

interface Ov {
  leads_total: number; by_type: Record<string, number>; high_priority: number; contacted: number; interested: number; won: number
  known_value: { by_currency: Record<string, number>; with_budget: number; budget_unknown: number }
  by_stage: Record<string, number>
}

const ACTION_META: Record<Action['kind'], { label: string; icon: typeof Bell; tone: string }> = {
  deadline: { label: 'Deadline approaching', icon: AlarmClock, tone: 'text-bad' },
  contact: { label: 'Worth contacting', icon: MessageSquare, tone: 'text-ok' },
  follow_up: { label: 'Follow-up due', icon: Bell, tone: 'text-warn' },
  update: { label: 'New development', icon: RefreshCw, tone: 'text-accent' },
  research: { label: 'Worth researching', icon: Lightbulb, tone: 'text-accent' },
}

export default function Dashboard() {
  const ov = useFetch<Ov>('/api/overview')
  const acts = useFetch<Action[]>('/api/actions')
  const searches = useSearches(3)
  const o = ov.data
  const running = searches.data?.filter(s => s.status === 'running') ?? []
  const last = searches.data?.find(s => s.status !== 'running')
  const kv = o?.known_value

  return <div className="mx-auto flex max-w-7xl flex-col gap-6 px-8 py-7">
    {/* What the product is + what it's doing now */}
    <section className="hero-glow relative overflow-hidden rounded-3xl border border-line p-8 shadow-[var(--shadow-card)]">
      <div className="max-w-3xl">
        <span className="inline-flex items-center gap-1.5 rounded-full border border-primary/25 bg-primary/10 px-3 py-1 text-[12px] font-medium text-accent">AI research team · runs on your PC</span>
        <h1 className="mt-3 text-3xl leading-tight font-bold tracking-tight">Find clients who need software and game development — before your competitors do.</h1>
        <p className="mt-2 text-[14px] text-muted">RAVAN AI's research team searches the web for businesses asking for developers, businesses that fit your ideal client, and companies whose news suggests they will need help soon. You review the results and decide whom to contact.</p>
      </div>
      <div className="mt-5 flex flex-wrap items-center gap-3">
        <a href={href('find')} className="inline-flex items-center gap-2 rounded-full bg-primary px-5 py-2.5 font-semibold text-white shadow-lg shadow-primary/30 hover:brightness-110"><Search size={16} />Find clients now</a>
        <StatusLine running={running.length} last={last} />
      </div>
    </section>

    <ErrorNote error={ov.error} />
    {o && <section aria-label="Business summary" className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
      <Metric icon={Users} n={o.leads_total} label="Total potential clients" help="Every business RAVAN has found so far, of all kinds." to={href('clients')} />
      <Metric icon={Crosshair} n={o.by_type.ACTIVE_REQUIREMENT ?? 0} label="Clients looking for developers now" help="They have publicly asked for a service you offer." to={href('clients', { type: 'ACTIVE_REQUIREMENT' })} />
      <Metric icon={Telescope} n={o.by_type.EMERGING_SIGNAL ?? 0} label="Future business opportunities" help="Funding, launches or expansions that may lead to work. Not a request yet." to={href('clients', { type: 'EMERGING_SIGNAL' })} />
      <Metric icon={Flame} n={o.high_priority} label="High-priority opportunities" help="Recent, relevant, with evidence, and not expired." to={href('clients', { priority: 'high' })} accent />
      <Metric icon={MessageSquare} n={o.contacted} label="Clients contacted" help="Clients you marked as contacted, or further along." to={href('clients', { stage_group: 'contacted' })} />
      <Metric icon={Handshake} n={o.interested} label="Interested clients" help="Clients who replied, met you, or are negotiating." to={href('clients', { stage_group: 'interested' })} />
      <Metric icon={Trophy} n={o.won} label="Projects won" help="Clients you marked as won." to={href('clients', { stage: 'WON' })} />
      <a href={href('clients', { type: 'ACTIVE_REQUIREMENT' })} className="group flex flex-col rounded-xl border border-line bg-surface p-4 hover:border-primary">
        <div className="flex items-center gap-2 text-[12px] text-muted"><Wallet size={15} className="text-accent" />Known potential project value</div>
        <div className="mt-2 text-2xl font-semibold">{kv && Object.keys(kv.by_currency).length ? Object.entries(kv.by_currency).map(([c, v]) => money(v, c)).join(' + ') : 'None disclosed yet'}</div>
        <p className="mt-1 text-[12px] text-muted">Only budgets clients stated publicly ({kv?.with_budget ?? 0} client{kv?.with_budget === 1 ? '' : 's'}). {kv?.budget_unknown ?? 0} open request{kv?.budget_unknown === 1 ? '' : 's'} did not state a budget. Nothing is estimated.</p>
      </a>
    </section>}

    <div className="grid grid-cols-1 gap-6 xl:grid-cols-[minmax(0,1fr)_360px]">
      <section aria-labelledby="todo" className="rounded-2xl border border-line bg-surface">
        <header className="flex items-center justify-between border-b border-line px-5 py-3.5">
          <h2 id="todo" className="font-semibold">Today's recommended actions</h2>
          <a href={href('clients', { priority: 'high,medium' })} className="text-[12px] text-accent">All open opportunities</a>
        </header>
        {acts.data && acts.data.length === 0 && <div className="p-6 text-[13px] text-muted">Nothing needs your attention right now. Start a search to find new clients.</div>}
        <ul className="divide-y divide-line">
          {acts.data?.slice(0, 8).map((a, i) => {
            const m = ACTION_META[a.kind]
            return <li key={i}><a href={href('clients', { open: String(a.lead_id) })} className="flex gap-3 px-5 py-3.5 hover:bg-raised">
              <m.icon size={18} className={`mt-0.5 shrink-0 ${m.tone}`} />
              <div className="min-w-0 flex-1">
                <div className="text-[11px] font-semibold tracking-wide text-muted uppercase">{m.label}</div>
                <div className="truncate font-medium">{a.company ? `${a.company} — ` : ''}{a.title}</div>
                <p className="line-clamp-2 text-[12px] text-muted">{a.why}</p>
              </div>
              <ArrowRight size={16} className="mt-1 shrink-0 text-muted" />
            </a></li>
          })}
        </ul>
      </section>

      <section aria-labelledby="start" className="flex flex-col gap-3">
        <h2 id="start" className="font-semibold">Start a search</h2>
        {(['client_hunter', 'lead_generator', 'opportunity_radar'] as const).map(e => {
          const Icon = { client_hunter: Crosshair, lead_generator: Compass, opportunity_radar: Telescope }[e]
          return <a key={e} href={`#/find/${e}`} className="flex items-start gap-3 rounded-xl border border-line bg-surface p-4 hover:border-primary">
            <Icon size={20} className="mt-0.5 shrink-0 text-accent" /><div><div className="font-medium">{SEARCH_KIND[e].title}</div><p className="text-[12px] text-muted">{SEARCH_KIND[e].desc}</p></div></a>
        })}
      </section>
    </div>

    <CampaignPanel collection="Mobile Gaming Clients" />

    {o && <section className="rounded-2xl border border-line bg-surface p-5">
      <div className="mb-3 flex items-center justify-between"><h2 className="font-semibold">Sales progress</h2><a href={href('sales')} className="text-[12px] text-accent">Open board</a></div>
      <div className="grid grid-cols-3 gap-2 text-center sm:grid-cols-7">
        {(['SHORTLISTED', 'CONTACTED', 'REPLIED', 'MEETING', 'NEGOTIATION', 'WON', 'LOST'] as const).map(k =>
          <a key={k} href={href('clients', { stage: k })} className="rounded-lg bg-raised px-2 py-3 hover:ring-1 hover:ring-primary">
            <div className="text-xl font-semibold">{o.by_stage[k] ?? 0}</div>
            <div className="text-[11px] text-muted">{{ SHORTLISTED: 'Shortlisted', CONTACTED: 'Contacted', REPLIED: 'Replied', MEETING: 'Meeting', NEGOTIATION: 'Negotiating', WON: 'Won', LOST: 'Lost' }[k]}</div></a>)}
      </div>
    </section>}

    {running.length > 0 && <section className="flex flex-col gap-3"><h2 className="font-semibold">Searching now</h2>{running.map(s => <SearchCard key={s.id} s={s} />)}</section>}
  </div>
}

function StatusLine({ running, last }: { running: number; last?: { status: string; created_at: string; new_clients: number; researchers: { problem: string | null }[] } }) {
  if (running) return <span className="inline-flex items-center gap-2 rounded-lg bg-raised px-3 py-2 text-[13px]"><Loader2 size={14} className="animate-spin text-accent" />Your research team is searching now ({running} search{running > 1 ? 'es' : ''})</span>
  if (!last) return <span className="text-[13px] text-muted">No searches yet. Start your first one.</span>
  if (last.status === 'failed') return <span className="rounded-lg bg-warn/10 px-3 py-2 text-[13px] text-warn">Last search could not finish: {plainProblem(last.researchers.find(r => r.problem)?.problem)}</span>
  return <span className="text-[13px] text-muted">Idle · last search started {ago(last.created_at)} and found {last.new_clients} new client{last.new_clients === 1 ? '' : 's'}.</span>
}

function Metric({ icon: Icon, n, label, help, to, accent }: { icon: typeof Users; n: number; label: string; help: string; to: string; accent?: boolean }) {
  return <a href={to} className={`group flex flex-col rounded-xl border bg-surface p-4 hover:border-primary ${accent ? 'border-ok/40' : 'border-line'}`}>
    <div className="flex items-center gap-2 text-[12px] text-muted"><Icon size={15} className={accent ? 'text-ok' : 'text-accent'} />{label}</div>
    <div className="mt-2 text-3xl font-semibold">{n}</div>
    <p className="mt-1 text-[12px] text-muted">{help}</p>
  </a>
}
