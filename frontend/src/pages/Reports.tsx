import { useState } from 'react'
import { Download, Printer } from 'lucide-react'
import { STAGE, money } from '../lib/terms'
import { ErrorNote, useFetch } from '../components/ui'
import { PageHeader, href } from '../App'

interface Report {
  generated_at: string; period_days: number; new_today: number; new_in_period: number; active_requirements: number
  verified_by_owner: number; evidence_backed: number; potential_customers: number; future_opportunities: number
  by_source: [string, number][]; by_stage: Record<string, number>; won: number
  known_value: { by_currency: Record<string, number>; with_budget: number; budget_unknown: number }
  budgets: { lead_id: number; title: string; company: string | null; budget: string }[]
  searches: { succeeded: number; failed: number; by_agent: Record<string, number> }
  expenses: { additional_spend: number; note: string; claude_api_equivalent_usd: number }
}

export default function Reports() {
  const [days, setDays] = useState(7)
  const { data: r, error } = useFetch<Report>(`/api/report?days=${days}`, [days])
  const maxSrc = Math.max(1, ...(r?.by_source.map(s => s[1]) ?? [1]))
  const stages = ['DISCOVERED', 'SHORTLISTED', 'CONTACTED', 'REPLIED', 'MEETING', 'NEGOTIATION', 'WON', 'LOST']
  const maxStage = Math.max(1, ...stages.map(s => r?.by_stage[s] ?? 0))

  return <div className="mx-auto max-w-6xl pb-10">
    <PageHeader title="Business Report" subtitle="A summary of what RAVAN found and how your sales are progressing. Built only from recorded results."
      actions={<div className="flex flex-wrap gap-2 print:hidden">
        <select aria-label="Report period" value={days} onChange={e => setDays(+e.target.value)}>
          <option value={7}>Last 7 days</option><option value={30}>Last 30 days</option><option value={90}>Last 90 days</option></select>
        <a href="/api/report/clients.csv" className="inline-flex items-center gap-1.5 rounded-md border border-line bg-raised px-3 py-1.5 text-[13px] hover:border-primary"><Download size={14} />Export client list (CSV)</a>
        <button onClick={() => print()} className="inline-flex items-center gap-1.5 rounded-md bg-primary px-3 py-1.5 text-[13px] font-medium text-white hover:brightness-110"><Printer size={14} />Print / save as PDF</button>
      </div>} />
    <div className="flex flex-col gap-5 px-8">
      <ErrorNote error={error} />
      {r && <>
        <p className="text-[12px] text-muted">Generated {new Date(r.generated_at).toLocaleString()} · period: last {r.period_days} days</p>
        <section className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <Tile n={r.new_today} l="New opportunities today" />
          <Tile n={r.new_in_period} l={`New in the last ${r.period_days} days`} />
          <Tile n={r.active_requirements} l="Clients needing services now" sub={`${r.evidence_backed} with source confirmed · ${r.verified_by_owner} checked by you`} />
          <Tile n={r.future_opportunities} l="Future business opportunities" />
          <Tile n={r.potential_customers} l="Potential customers" />
          <Tile n={r.by_stage.CONTACTED ?? 0} l="Currently contacted" />
          <Tile n={r.won} l="Projects won" />
          <Tile t={Object.keys(r.known_value.by_currency).length ? Object.entries(r.known_value.by_currency).map(([c, v]) => money(v, c)).join(' + ') : '—'}
            l="Known project budgets (open)" sub={`${r.known_value.with_budget} stated · ${r.known_value.budget_unknown} not stated`} />
        </section>

        <div className="grid gap-5 lg:grid-cols-2">
          <Panel title="Where opportunities were found">
            {r.by_source.length === 0 ? <p className="text-muted">No data yet.</p> : <ul className="flex flex-col gap-2">{r.by_source.map(([s, n]) =>
              <li key={s} className="grid grid-cols-[150px_1fr_30px] items-center gap-2 text-[13px]"><span className="truncate" title={s}>{s}</span>
                <span className="h-2.5 rounded-full bg-raised"><span className="block h-full rounded-full bg-primary" style={{ width: `${(n / maxSrc) * 100}%` }} /></span><span className="text-right">{n}</span></li>)}</ul>}
          </Panel>
          <Panel title="Sales progress">
            <ul className="flex flex-col gap-2">{stages.map(s =>
              <li key={s} className="grid grid-cols-[150px_1fr_30px] items-center gap-2 text-[13px]"><span>{STAGE[s]}</span>
                <span className="h-2.5 rounded-full bg-raised"><span className={`block h-full rounded-full ${s === 'WON' ? 'bg-ok' : 'bg-accent'}`} style={{ width: `${((r.by_stage[s] ?? 0) / maxStage) * 100}%` }} /></span><span className="text-right">{r.by_stage[s] ?? 0}</span></li>)}</ul>
          </Panel>
        </div>

        <Panel title="Opportunities with a stated budget">
          {r.budgets.length === 0 ? <p className="text-muted">No open opportunity has stated a budget yet.</p> :
            <table className="w-full text-left text-[13px]"><thead className="text-[11px] text-muted uppercase"><tr><th className="py-1">Client</th><th>Need</th><th>Budget as stated</th></tr></thead>
              <tbody>{r.budgets.map(b => <tr key={b.lead_id} className="border-t border-line"><td className="py-1.5"><a className="hover:underline" href={href('clients', { open: String(b.lead_id) })}>{b.company ?? '—'}</a></td><td>{b.title}</td><td>{b.budget}</td></tr>)}</tbody></table>}
        </Panel>

        <div className="grid gap-5 lg:grid-cols-2">
          <Panel title="Research activity">
            <p className="text-[13px]">{r.searches.succeeded} research runs completed, {r.searches.failed} could not finish.</p>
            <p className="mt-1 text-[12px] text-muted">{Object.entries(r.searches.by_agent).map(([a, n]) => `${a}: ${n}`).join(' · ')}</p>
          </Panel>
          <Panel title="Operating cost">
            <p className="text-[13px]"><b>Additional spend: {money(r.expenses.additional_spend, 'USD')}</b>. {r.expenses.note}</p>
            <p className="mt-1 text-[12px] text-muted">For reference, Claude reports the API-equivalent value of its usage as {money(r.expenses.claude_api_equivalent_usd, 'USD')}. This is not billed on a subscription, but it does use your plan's usage allowance.</p>
          </Panel>
        </div>
        <p className="text-[11px] text-muted">Time saved is not shown: it has not been measured against a manual research baseline yet.</p>
      </>}
    </div>
  </div>
}

const Tile = ({ n, t, l, sub }: { n?: number; t?: string; l: string; sub?: string }) =>
  <div className="rounded-xl border border-line bg-surface p-4 break-inside-avoid"><div className="text-2xl font-semibold">{t ?? n}</div><div className="text-[12px] text-muted">{l}</div>{sub && <div className="mt-1 text-[11px] text-muted">{sub}</div>}</div>
const Panel = ({ title, children }: { title: string; children: React.ReactNode }) =>
  <section className="rounded-xl border border-line bg-surface p-5 break-inside-avoid"><h2 className="mb-3 font-semibold">{title}</h2>{children}</section>
