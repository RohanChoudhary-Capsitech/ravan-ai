import { useEffect, useState } from 'react'
import { Archive, Check, ExternalLink, Eye, Search, Star, Users, X } from 'lucide-react'
import { api, type Lead } from '../lib/api'
import { Badge, Button, Empty, ErrorNote, Field, ago, label, statusTone, useFetch } from '../components/ui'
import { PageHeader, go } from '../App'

const FILTERS = {
  type: ['ACTIVE_REQUIREMENT', 'EMERGING_SIGNAL', 'ICP_PROSPECT'],
  fulfillment: ['PERSONAL', 'AGENCY', 'BOTH', 'NEEDS_REVIEW'],
  verification: ['VERIFIED', 'PARTIALLY_VERIFIED', 'UNVERIFIED', 'REJECTED'],
  stage: ['DISCOVERED', 'SHORTLISTED', 'CONTACTED', 'REPLIED', 'MEETING', 'NEGOTIATION', 'WON', 'LOST', 'ARCHIVED'],
  agent: ['claude', 'codex', 'antigravity', 'manual'],
} as const
type FKey = keyof typeof FILTERS

export default function Leads({ leadId }: { leadId?: number }) {
  const [f, setF] = useState<Partial<Record<FKey | 'q' | 'sort', string>>>({ sort: 'score' })
  const qs = new URLSearchParams(Object.entries(f).filter(([, v]) => v) as [string, string][]).toString()
  const leads = useFetch<Lead[]>(`/api/leads?${qs}`)
  const rows = leads.data ?? []

  return <>
    <PageHeader title="Leads" subtitle="Every stored opportunity. Verification, intent, fit and sales stage are tracked separately." />
    <div className="flex flex-wrap items-end gap-2 border-b border-line px-6 py-3">
      <div className="relative">
        <Search size={14} className="absolute top-2.5 left-2.5 text-muted" />
        <input aria-label="Search leads" placeholder="Search title, company, service…" className="w-64 pl-8" value={f.q ?? ''} onChange={e => setF({ ...f, q: e.target.value })} />
      </div>
      {(Object.keys(FILTERS) as FKey[]).map(k => <select key={k} aria-label={k} value={f[k] ?? ''} onChange={e => setF({ ...f, [k]: e.target.value })}>
        <option value="">{label(k)}: all</option>
        {FILTERS[k].map(v => <option key={v} value={v}>{label(v)}</option>)}
      </select>)}
      <select aria-label="Sort" value={f.sort} onChange={e => setF({ ...f, sort: e.target.value })}>
        <option value="score">Sort: score</option><option value="newest">Sort: newest found</option>
        <option value="published">Sort: publication date</option><option value="deadline">Sort: deadline</option>
      </select>
      <span className="ml-auto text-[12px] text-muted">{rows.length} leads</span>
    </div>
    <div className="p-6">
      <ErrorNote error={leads.error} />
      {rows.length === 0 && !leads.loading ? <Empty icon={<Users />} title="No leads match">
        Run a research task, or import an existing report under Settings → Import.</Empty> :
        <div className="overflow-x-auto rounded-xl border border-line bg-surface">
          <table className="w-full text-left text-[13px]">
            <thead className="border-b border-line text-[11px] tracking-wide text-muted uppercase">
              <tr>{['Score', 'Opportunity', 'Type', 'Fit', 'Verification', 'Published', 'Stage', 'Agents'].map(h => <th key={h} className="px-3 py-2 font-medium">{h}</th>)}</tr>
            </thead>
            <tbody>{rows.map(l => {
              const score = l.score_override ?? l.score
              return <tr key={l.id} tabIndex={0} onClick={() => go('leads', l.id)} onKeyDown={e => e.key === 'Enter' && go('leads', l.id)}
                className={`cursor-pointer border-b border-line/60 last:border-0 hover:bg-raised ${leadId === l.id ? 'bg-primary/10' : ''}`}>
                <td className="px-3 py-2"><span className={`font-mono font-semibold ${score != null && score >= 60 ? 'text-ok' : score != null && score <= 20 ? 'text-bad' : ''}`}>{score ?? '—'}</span>{l.score_override != null && <span className="text-muted">*</span>}</td>
                <td className="max-w-md px-3 py-2"><div className="truncate font-medium">{l.title}</div>
                  <div className="truncate text-[12px] text-muted">{[l.company, l.source_platform, l.budget_text].filter(Boolean).join(' · ')}</div></td>
                <td className="px-3 py-2"><Badge tone="accent">{label(l.opportunity_type)}</Badge></td>
                <td className="px-3 py-2"><Badge>{label(l.fulfillment)}</Badge></td>
                <td className="px-3 py-2"><Badge tone={statusTone(l.verification_status)}>{label(l.verification_status)}</Badge></td>
                <td className="px-3 py-2 whitespace-nowrap text-muted">{l.publication_date ?? 'unknown'}</td>
                <td className="px-3 py-2"><Badge tone={statusTone(l.sales_stage)}>{label(l.sales_stage)}</Badge></td>
                <td className="px-3 py-2 text-[12px] text-muted">{l.agents.join(', ')}</td>
              </tr>
            })}</tbody>
          </table>
        </div>}
    </div>
    {leadId != null && <LeadDrawer id={leadId} onClose={() => go('leads')} onChange={leads.reload} />}
  </>
}

function LeadDrawer({ id, onClose, onChange }: { id: number; onClose: () => void; onChange: () => void }) {
  const lead = useFetch<Lead>(`/api/leads/${id}`)
  const [err, setErr] = useState<string | null>(null)
  const [note, setNote] = useState('')
  const [ovr, setOvr] = useState({ score: '', reason: '' })
  useEffect(() => { const k = (e: KeyboardEvent) => e.key === 'Escape' && onClose(); addEventListener('keydown', k); return () => removeEventListener('keydown', k) }, [onClose])
  const l = lead.data

  async function patch(body: object) {
    setErr(null)
    try { lead.setData(await api.patch<Lead>(`/api/leads/${id}`, body)); onChange() } catch (e) { setErr((e as Error).message) }
  }
  async function addNote() {
    if (!note.trim()) return
    try { lead.setData(await api.post<Lead>(`/api/leads/${id}/notes`, { text: note })); setNote('') } catch (e) { setErr((e as Error).message) }
  }
  async function resolveDup(did: number, action: string) {
    if (action === 'merged' && !confirm('Merge that lead into this one? Its evidence, notes and history move here and it is removed as a separate lead.')) return
    await api.post(`/api/duplicates/${did}/${action}${action === 'merged' ? `?keep=${id}` : ''}`); lead.reload()
  }

  return <div className="fixed inset-0 z-20 flex justify-end bg-black/50" onClick={onClose}>
    <aside role="dialog" aria-modal="true" aria-label="Lead details" onClick={e => e.stopPropagation()}
      className="flex h-full w-full max-w-2xl flex-col overflow-y-auto border-l border-line bg-surface">
      {!l ? <div className="p-6 text-muted">{lead.error ?? 'Loading…'}</div> : <>
        <header className="sticky top-0 z-10 border-b border-line bg-surface px-5 py-4">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0"><h2 className="text-base font-semibold">{l.title}</h2>
              <div className="mt-0.5 text-[13px] text-muted">{[l.company, l.buyer !== l.company && l.buyer, l.country, l.industry].filter(Boolean).join(' · ') || 'Company unknown'}</div></div>
            <button aria-label="Close" onClick={onClose} className="rounded p-1 hover:bg-raised"><X size={18} /></button>
          </div>
          <div className="mt-3 flex flex-wrap gap-1.5">
            <Badge tone="accent">{label(l.opportunity_type)}</Badge>
            <Badge tone={statusTone(l.verification_status)}>{label(l.verification_status)}</Badge>
            <Badge tone={statusTone(l.opportunity_state)}>State: {label(l.opportunity_state)}</Badge>
            <Badge tone={statusTone(l.sales_stage)}>{label(l.sales_stage)}</Badge>
            <Badge>{label(l.fulfillment)}</Badge>
            {l.is_mock ? <Badge tone="warn">MOCK DATA</Badge> : null}
          </div>
          <div className="mt-3 flex flex-wrap gap-2">
            <Button onClick={() => patch({ sales_stage: 'SHORTLISTED' })}><Star size={13} />Shortlist</Button>
            <Button onClick={() => patch({ opportunity_state: 'WATCHLIST' })}><Eye size={13} />Watch</Button>
            <Button onClick={() => patch({ verification_status: 'VERIFIED' })} title="Mark verified after you checked the source yourself"><Check size={13} />I verified it</Button>
            <Button variant="danger" onClick={() => patch({ verification_status: 'REJECTED' })}><X size={13} />Reject</Button>
            <Button variant="ghost" onClick={() => patch({ sales_stage: 'ARCHIVED' })}><Archive size={13} />Archive</Button>
          </div>
          <ErrorNote error={err} />
        </header>

        <div className="flex flex-col gap-5 px-5 py-4 text-[13px]">
          <Sec title="Requirement">
            <p className="whitespace-pre-wrap">{l.description || '—'}</p>
            <dl className="mt-3 grid grid-cols-[140px_1fr] gap-x-3 gap-y-1.5">
              <dt className="text-muted">Service</dt><dd>{l.service || '—'}</dd>
              <dt className="text-muted">Budget</dt><dd>{l.budget_text || 'Not stated'}</dd>
              <dt className="text-muted">Published</dt><dd>{l.publication_date || 'Unknown'}</dd>
              <dt className="text-muted">Deadline</dt><dd>{l.deadline || 'None stated'}</dd>
              <dt className="text-muted">Source</dt><dd className="break-all"><a href={l.source_url} target="_blank" rel="noreferrer noopener" className="inline-flex items-center gap-1 text-accent underline">{l.source_platform || 'source'} <ExternalLink size={12} /></a></dd>
              {l.website && <><dt className="text-muted">Website</dt><dd className="break-all">{l.website}</dd></>}
            </dl>
          </Sec>

          <Sec title={`Evidence (${l.evidence?.length ?? 0})`}>
            {l.evidence?.length ? l.evidence.map(e => <figure key={e.id} className="mb-2 rounded-md border-l-2 border-primary bg-bg px-3 py-2">
              <blockquote className="italic">“{e.quote}”</blockquote>
              {e.paid_evidence && <div className="mt-1 text-ok">Paid: {e.paid_evidence}</div>}
              <figcaption className="mt-1 text-[11px] text-muted">{e.provider} · {e.task_id} · <a className="underline" href={e.source_url} target="_blank" rel="noreferrer noopener">{e.source_url}</a></figcaption>
            </figure>) : <p className="text-bad">No supporting evidence stored.</p>}
          </Sec>

          <Sec title="Qualification">
            <div className="flex items-baseline gap-3"><span className="font-mono text-2xl font-semibold">{l.score_override ?? l.score ?? '—'}</span>
              {l.score_override != null && <span className="text-muted">override (computed {l.score}): {l.override_reason}</span>}</div>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {Object.entries(l.score_breakdown).filter(([k]) => k !== 'gates').map(([k, v]) => <Badge key={k}>{label(k)} {String(v)}</Badge>)}
            </div>
            <dl className="mt-3 grid grid-cols-[140px_1fr] gap-x-3 gap-y-1.5">
              <dt className="text-muted">Buying intent</dt><dd><Badge tone={statusTone(l.buying_intent)}>{l.buying_intent}</Badge></dd>
              <dt className="text-muted">Personal fit</dt><dd><Badge tone={statusTone(l.personal_fit)}>{l.personal_fit}</Badge></dd>
              <dt className="text-muted">Agency fit</dt><dd><Badge tone={statusTone(l.agency_fit)}>{l.agency_fit}</Badge></dd>
            </dl>
            {l.qualification_reason && <p className="mt-2">{l.qualification_reason}</p>}
            {l.signal_explanation && <><h4 className="mt-3 font-medium">Signal</h4><p>{l.signal_explanation}</p></>}
            {l.alternative_explanations && <><h4 className="mt-3 font-medium">Alternative explanations</h4><p>{l.alternative_explanations}</p></>}
            <details className="mt-3"><summary className="cursor-pointer text-muted">Override score</summary>
              <div className="mt-2 flex flex-wrap items-end gap-2">
                <Field label="Score"><input type="number" min={0} max={100} className="w-20" value={ovr.score} onChange={e => setOvr({ ...ovr, score: e.target.value })} /></Field>
                <Field label="Reason (required)"><input className="w-64" value={ovr.reason} onChange={e => setOvr({ ...ovr, reason: e.target.value })} /></Field>
                <Button onClick={() => patch({ score_override: ovr.score === '' ? null : Number(ovr.score), override_reason: ovr.reason })}>Save</Button>
              </div></details>
          </Sec>

          {(l.red_flags.length > 0 || l.missing_info.length > 0) && <Sec title="Red flags & missing information">
            <div className="flex flex-wrap gap-1.5">{l.red_flags.map(r => <Badge key={r} tone="bad">{r}</Badge>)}{l.missing_info.map(r => <Badge key={r} tone="warn">missing: {r}</Badge>)}</div>
          </Sec>}

          <Sec title="Contact & next action">
            {l.contact_channels.length ? <ul className="list-disc pl-4">{l.contact_channels.map(c => <li key={c} className="break-all">{c}</li>)}</ul> : <p className="text-muted">No public contact channel recorded.</p>}
            {l.next_action && <p className="mt-2"><span className="text-muted">Next: </span>{l.next_action}</p>}
            <p className="mt-2 text-[11px] text-muted">RAVAN never sends messages. Contact happens manually after your review.</p>
          </Sec>

          {l.duplicates && l.duplicates.length > 0 && <Sec title="Possible duplicates">
            {l.duplicates.map(d => <div key={d.id} className="flex items-center gap-2"><a className="flex-1 truncate text-accent underline" href={`#/leads/${d.lead_id === l.id ? d.other_lead_id : d.lead_id}`}>{d.other_title}</a>
              <span className="text-[11px] text-muted">{d.reason}</span><Button variant="ghost" onClick={() => resolveDup(d.id, 'merged')}>Merge into this</Button><Button variant="ghost" onClick={() => resolveDup(d.id, 'dismissed')}>Not a duplicate</Button></div>)}
          </Sec>}

          <Sec title="Notes">
            <div className="flex gap-2"><input className="flex-1" placeholder="Add a note…" value={note} onChange={e => setNote(e.target.value)} onKeyDown={e => e.key === 'Enter' && addNote()} /><Button onClick={addNote}>Add</Button></div>
            <ul className="mt-2 flex flex-col gap-1.5">{l.notes?.map(n => <li key={n.id}><span className="text-[11px] text-muted">{ago(n.ts)} · </span>{n.text}</li>)}</ul>
          </Sec>

          <Sec title="History">
            <ul className="flex flex-col gap-1 text-[12px] text-muted">{l.history?.map(h => <li key={h.id}>{new Date(h.ts).toLocaleString([], { dateStyle: 'short', timeStyle: 'short' })} · {h.action} {Object.keys(h.detail).length > 0 && <code>{JSON.stringify(h.detail)}</code>}</li>)}</ul>
          </Sec>
        </div>
      </>}
    </aside>
  </div>
}

const Sec = ({ title, children }: { title: string; children: React.ReactNode }) =>
  <section><h3 className="mb-2 text-[11px] font-semibold tracking-wide text-muted uppercase">{title}</h3>{children}</section>
