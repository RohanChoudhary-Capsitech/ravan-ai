import { useEffect, useState } from 'react'
import { Archive, CalendarClock, Check, ChevronDown, Copy, ExternalLink, Eye, Info, Mail, MapPin, Star, Wallet, X } from 'lucide-react'
import { api, type Lead } from '../lib/api'
import { AGENT_SHORT, CHECK, FIT, PRIORITY, QUOTE, SECOND, STAGE, TYPE } from '../lib/terms'
import { Badge, Button, ErrorNote, ago, useFetch } from './ui'
import { href } from '../App'

export const why = (l: Lead) => l.qualification_reason || l.signal_explanation || 'No reason recorded.'
const budgetNoCurrency = (t: string) => /\d/.test(t) && !/[$€£₹¥]|\b[A-Z]{3}\b/.test(t)
export const clientName =(l: Lead) => l.company || l.buyer || 'Unnamed client'

export function PriorityDot({ p }: { p: string }) {
  const c = { high: 'bg-ok', medium: 'bg-warn', low: 'bg-muted/60', closed: 'bg-line' }[p] ?? 'bg-line'
  return <span className="inline-flex items-center gap-1.5 text-[12px] font-medium" title={PRIORITY[p]?.label}>
    <span className={`h-2.5 w-2.5 rounded-full ${c}`} />{PRIORITY[p]?.label ?? p}</span>
}

/** Which AI researcher(s) found this client. Several = independently found by more than one agent. */
export function FoundBy({ agents }: { agents: string[] }) {
  return <span className="inline-flex flex-wrap items-center gap-1" title={agents.length > 1 ? 'Found independently by more than one AI researcher' : 'The AI researcher that found this client'}>
    <span className="text-[11px] text-muted">Found by</span>
    {agents.map(a => <span key={a} className="rounded border border-line bg-raised px-1.5 py-0.5 text-[11px] font-medium">{AGENT_SHORT[a] ?? a}</span>)}
  </span>
}

const PLATFORM: Record<string, string> = { android: 'Android', ios: 'iOS', both: 'Android + iOS', other: 'Not mobile' }
const SIZE: Record<string, string> = { small: 'Small project (one developer)', medium: 'Medium project (small team)', large: 'Large project (agency-sized)' }
/** Platform, genre, engine and size exactly as the source stated them; nothing shown when unknown. */
export function GameFacts({ l }: { l: Lead }) {
  const facts = [l.platform && PLATFORM[l.platform], l.genre, l.engine, l.project_size && SIZE[l.project_size]].filter(Boolean) as string[]
  if (!facts.length) return null
  return <div className="flex flex-wrap gap-1">{facts.map(f => <span key={f} className="rounded-full bg-primary/10 px-2 py-0.5 text-[11px] font-medium text-accent">{f}</span>)}</div>
}

export function Tip({ text }: { text: string }) {
  return <span title={text} aria-label={text} className="inline-flex cursor-help text-muted"><Info size={13} /></span>
}

export function ClientCard({ l, onOpen }: { l: Lead; onOpen: () => void }) {
  return <article className="flex flex-col gap-3 rounded-xl border border-line bg-surface p-4 transition hover:border-primary/60">
    <div className="flex items-start justify-between gap-3">
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-2"><PriorityDot p={l.priority} /><Badge tone="accent">{TYPE[l.opportunity_type]?.short}</Badge><FoundBy agents={l.agents} /></div>
        <h3 className="mt-2 text-[15px] leading-snug font-semibold">{clientName(l)}</h3>
        <p className="mt-0.5 line-clamp-2 text-[13px] text-text/90">{l.title}</p>
        <div className="mt-1.5"><GameFacts l={l} /></div>
        {l.second_check === 'disputed' && <p className="mt-1.5 text-[12px] font-medium text-bad" title={l.second_check_detail ?? ''}>⚠ {SECOND.disputed.label} — read why first</p>}
        {l.second_check === 'confirmed' && <p className="mt-1.5 text-[12px] font-medium text-ok" title={l.second_check_detail ?? ''}>✓ {SECOND.confirmed.label} ({AGENT_SHORT[l.second_check_by ?? ''] ?? l.second_check_by})</p>}
        {l.quote_checks?.includes('not_found') && <p className="mt-1.5 text-[12px] font-medium text-bad" title={QUOTE.not_found.help}>⚠ {QUOTE.not_found.label} — check the source first</p>}
      </div>
    </div>
    <dl className="grid grid-cols-2 gap-x-3 gap-y-1.5 text-[12px]">
      <Info2 icon={<Wallet size={13} />} label="Budget" v={l.budget_text ? l.budget_text + (budgetNoCurrency(l.budget_text) ? ' (currency?)' : '') : 'Not stated'} />
      <Info2 icon={<CalendarClock size={13} />} label={l.deadline ? 'Deadline' : 'Discovered'} v={l.deadline ?? ago(l.created_at)} />
      <Info2 icon={<MapPin size={13} />} label="Found on" v={l.source_platform || 'Web'} />
      <Info2 icon={<Check size={13} />} label="Checked" v={CHECK[l.verification_status]?.label} title={CHECK[l.verification_status]?.help} />
    </dl>
    <div className="rounded-lg bg-raised px-3 py-2 text-[12px]">
      <div className="font-medium text-accent">Why contact them</div>
      <p className="mt-0.5 line-clamp-3 text-text/90">{why(l)}</p>
    </div>
    <div className="flex flex-wrap items-center justify-between gap-2 text-[12px]">
      <span className="text-muted">{FIT[l.fulfillment]} · {STAGE[l.sales_stage]}</span>
      <div className="flex gap-2">
        <a href={l.source_url} target="_blank" rel="noreferrer noopener" className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-muted hover:bg-raised hover:text-text">Source <ExternalLink size={12} /></a>
        <Button onClick={onOpen}>View details</Button>
      </div>
    </div>
  </article>
}

const Info2 = ({ icon, label, v, title }: { icon: React.ReactNode; label: string; v?: string; title?: string }) =>
  <div className="flex min-w-0 items-start gap-1.5" title={title}><span className="mt-0.5 text-muted">{icon}</span>
    <div className="min-w-0"><dt className="text-[10px] tracking-wide text-muted uppercase">{label}</dt><dd className="truncate">{v ?? '—'}</dd></div></div>

export function ClientDrawer({ id, onClose, onChange }: { id: number; onClose: () => void; onChange?: () => void }) {
  const lead = useFetch<Lead>(`/api/leads/${id}`)
  const [err, setErr] = useState<string | null>(null)
  const [draft, setDraft] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)
  const [note, setNote] = useState('')
  useEffect(() => { const k = (e: KeyboardEvent) => e.key === 'Escape' && onClose(); addEventListener('keydown', k); return () => removeEventListener('keydown', k) }, [onClose])
  useEffect(() => { setDraft(lead.data?.outreach_draft ?? null) }, [lead.data?.id]) // eslint-disable-line
  const l = lead.data

  async function patch(body: object) {
    setErr(null)
    try { lead.setData(await api.patch<Lead>(`/api/leads/${id}`, body)); onChange?.() } catch (e) { setErr((e as Error).message) }
  }
  const [checking, setChecking] = useState(false)
  const [verifying, setVerifying] = useState<string | null>(null)  // task id of a running second check
  useEffect(() => {
    if (!verifying) return
    const t = window.setInterval(async () => {
      try {
        const task = await api.get<{ status: string; failure_reason: string | null }>(`/api/tasks/${verifying}`)
        if (!['queued', 'running'].includes(task.status)) {
          setVerifying(null); lead.reload(); onChange?.()
          if (task.status !== 'succeeded') setErr(`The second check did not finish: ${task.failure_reason ?? task.status}`)
        }
      } catch (e) { setErr((e as Error).message); setVerifying(null) }
    }, 5000)
    return () => clearInterval(t)
  }, [verifying]) // eslint-disable-line
  async function resolveDup(did: number, other: string, action: 'merged' | 'dismissed') {
    if (action === 'merged' && !confirm(`Combine "${other}" into this client?

Its quotes, notes, sales progress and history move here, missing details are filled in, and it disappears as a separate client. A backup is a good idea first (Business Profile > Backups).`)) return
    setErr(null)
    try { await api.post(`/api/duplicates/${did}/${action}${action === 'merged' ? `?keep=${id}` : ''}`); lead.reload(); onChange?.() } catch (e) { setErr((e as Error).message) }
  }
  async function reverify() {
    setErr(null)
    try { setVerifying((await api.post<{ id: string }>(`/api/leads/${id}/reverify`)).id) } catch (e) { setErr((e as Error).message) }
  }
  async function checkQuotes() {
    setChecking(true); setErr(null)
    try { await api.post(`/api/leads/${id}/check-quotes`, {}); lead.reload(); onChange?.() } catch (e) { setErr((e as Error).message) } finally { setChecking(false) }
  }
  async function prepare() {
    try { setDraft((await api.get<{ text: string }>(`/api/leads/${id}/draft`)).text) } catch (e) { setErr((e as Error).message) }
  }
  async function copy() {
    if (!draft) return
    try { await navigator.clipboard.writeText(draft); setCopied(true); setTimeout(() => setCopied(false), 1500) } catch { setErr('Copy failed — select the text and copy it manually.') }
  }
  async function addNote() {
    if (!note.trim()) return
    try { lead.setData(await api.post<Lead>(`/api/leads/${id}/notes`, { text: note })); setNote('') } catch (e) { setErr((e as Error).message) }
  }

  return <div className="fixed inset-0 z-30 flex justify-end bg-black/50 print:hidden" onClick={onClose}>
    <aside role="dialog" aria-modal="true" aria-label="Client details" onClick={e => e.stopPropagation()}
      className="flex h-full w-full max-w-2xl flex-col overflow-y-auto border-l border-line bg-surface">
      {!l ? <div className="p-6 text-muted">{lead.error ?? 'Loading…'}</div> : <>
        <header className="sticky top-0 z-10 border-b border-line bg-surface px-6 py-4">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2"><PriorityDot p={l.priority} /><Badge tone="accent">{TYPE[l.opportunity_type]?.label}</Badge><FoundBy agents={l.agents} />
                {l.is_mock ? <Badge tone="warn">TEST DATA</Badge> : null}</div>
              <h2 className="mt-2 text-lg font-semibold">{clientName(l)}</h2>
              <p className="text-[13px] text-muted">{[l.country, l.industry].filter(Boolean).join(' · ')}</p>
            </div>
            <button aria-label="Close" onClick={onClose} className="rounded p-1 hover:bg-raised"><X size={18} /></button>
          </div>
        </header>

        <div className="flex flex-col gap-6 px-6 py-5 text-[13px]">
          <Section title="What they need">
            <p className="font-medium">{l.title}</p>
            <div className="mt-1.5"><GameFacts l={l} /></div>
            {l.description && <p className="mt-1 whitespace-pre-wrap text-text/85">{l.description}</p>}
            <dl className="mt-3 grid grid-cols-[130px_1fr] gap-x-3 gap-y-1.5">
              <dt className="text-muted">Budget</dt><dd>{l.budget_text ? `${l.budget_text}${budgetNoCurrency(l.budget_text) ? ' (currency not stated)' : ''}` : 'Not stated by the client'}</dd>
              <dt className="text-muted">Deadline</dt><dd>{l.deadline || 'None stated'}</dd>
              <dt className="text-muted">Published</dt><dd>{l.publication_date || 'Date not shown on the source'}</dd>
              <dt className="text-muted">Discovered</dt><dd>{new Date(l.created_at).toLocaleDateString()} ({ago(l.created_at)})</dd>
              <dt className="text-muted">Suitable for</dt><dd>{FIT[l.fulfillment]}</dd>
              <dt className="text-muted">Checked</dt><dd className="flex items-center gap-1.5">{CHECK[l.verification_status]?.label}<Tip text={CHECK[l.verification_status]?.help ?? ''} /></dd>
            </dl>
            <a href={l.source_url} target="_blank" rel="noreferrer noopener" className="mt-3 inline-flex items-center gap-1.5 rounded-md bg-primary px-3 py-1.5 font-medium text-white hover:brightness-110">
              Open original post on {l.source_platform || 'source'} <ExternalLink size={13} /></a>
          </Section>

          <Section title="Why contact them">
            <p>{why(l)}</p>
            {l.opportunity_type === 'EMERGING_SIGNAL' && l.alternative_explanations && <p className="mt-2 text-muted"><b className="text-text">Keep in mind:</b> {l.alternative_explanations}</p>}
            {l.next_action && <p className="mt-2"><b>Suggested next step:</b> {l.next_action}</p>}
            {(l.red_flags.length > 0) && <div className="mt-3"><div className="mb-1 text-muted">Things to be careful about</div>
              <ul className="list-disc pl-5">{l.red_flags.map(r => <li key={r}>{r}</li>)}</ul></div>}
          </Section>

          {l.evidence?.[0] && <Section title="What the original post says">
            {l.evidence.map(e => <div key={e.id} className="mb-2">
              <blockquote className="rounded-lg border-l-2 border-primary bg-raised px-3 py-2 italic">“{e.quote}”</blockquote>
              <div className="mt-1 flex items-center gap-1.5 text-[12px]">
                {e.check_status ? <><Badge tone={QUOTE[e.check_status].tone}>{QUOTE[e.check_status].label}</Badge><Tip text={`${QUOTE[e.check_status].help} (${e.check_detail})`} /></>
                  : <span className="text-muted">Not checked yet</span>}
              </div>
            </div>)}
            <Button className="mt-1" disabled={checking} onClick={checkQuotes}>{checking ? 'Opening the source page…' : 'Check the quote on the source page'}</Button>
          </Section>}

          {!!l.duplicates?.length && <Section title="Possibly the same client">
            <p className="mb-2 text-muted">RAVAN found another entry that looks like the same business. If it is, combine them so you keep one record.</p>
            {l.duplicates.map(d => { const other = d.lead_id === l.id ? d.other_lead_id : d.lead_id
              return <div key={d.id} className="mb-2 rounded-lg border border-line px-3 py-2">
                <a className="font-medium text-accent underline" href={href('clients', { open: String(other) })}>{d.other_title}</a>
                <div className="text-[11px] text-muted">{d.reason}</div>
                <div className="mt-2 flex flex-wrap gap-2">
                  <Button variant="primary" onClick={() => resolveDup(d.id, d.other_title, 'merged')}>Same client: combine into this one</Button>
                  <Button onClick={() => resolveDup(d.id, d.other_title, 'dismissed')}>Not the same</Button>
                </div>
              </div> })}
          </Section>}

          <Section title="Second opinion">
            {l.second_check ? <div className="flex flex-col gap-1">
              <div className="flex items-center gap-1.5"><Badge tone={SECOND[l.second_check].tone}>{SECOND[l.second_check].label}</Badge><Tip text={SECOND[l.second_check].help} /></div>
              {l.second_check_detail && <p className={l.second_check === 'confirmed' ? 'italic' : ''}>{l.second_check === 'disputed' ? 'Reason: ' : ''}{l.second_check_detail}</p>}
              <p className="text-[11px] text-muted">Checked by {AGENT_SHORT[l.second_check_by ?? ''] ?? l.second_check_by}{l.second_check_at && `, ${ago(l.second_check_at)}`}. This is an AI's opinion, not your own check.</p>
            </div> : <p className="text-muted">Ask a different AI researcher (not the one that found this client) to open the source and check it is genuine and still open.</p>}
            <Button className="mt-2" disabled={!!verifying} onClick={reverify}>{verifying ? 'Second AI is checking… (a few minutes; you can close this panel)' : l.second_check ? 'Check again with another AI' : 'Ask another AI to double-check'}</Button>
          </Section>

          <Section title="Contact this client">
            {l.contact_channels.length ? <p>How to reach them: {l.contact_channels.join(' · ')}</p> : <p className="text-muted">No public contact details were found. Use the original post.</p>}
            {draft === null ? <Button variant="primary" className="mt-3" onClick={prepare}><Mail size={14} />Prepare a message</Button> : <div className="mt-3 flex flex-col gap-2">
              <textarea rows={11} value={draft} onChange={e => setDraft(e.target.value)} aria-label="Message draft" className="leading-relaxed" />
              <p className="text-[11px] text-muted">Built only from your Business Profile and this opportunity. Replace anything in [brackets] before sending. RAVAN never sends messages for you.</p>
              <div className="flex flex-wrap gap-2">
                <Button onClick={copy}><Copy size={13} />{copied ? 'Copied' : 'Copy message'}</Button>
                <Button onClick={() => patch({ outreach_draft: draft })}>Save draft</Button>
                <Button variant="primary" onClick={() => patch({ outreach_draft: draft, sales_stage: 'CONTACTED' })}><Check size={13} />I sent it — mark as contacted</Button>
              </div>
            </div>}
            <label className="mt-3 flex flex-wrap items-center gap-2 text-muted">Remind me to follow up on
              <input type="date" value={l.follow_up_on ?? ''} onChange={e => patch({ follow_up_on: e.target.value || null })} /></label>
          </Section>

          <Section title="Sales progress">
            <div className="flex flex-wrap items-center gap-2">
              <select aria-label="Sales progress" value={l.sales_stage} onChange={e => patch({ sales_stage: e.target.value })}>
                {Object.entries(STAGE).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
              <Button onClick={() => patch({ sales_stage: 'SHORTLISTED' })}><Star size={13} />Shortlist</Button>
              <Button onClick={() => patch({ opportunity_state: 'WATCHLIST' })} title="Keep an eye on this for later"><Eye size={13} />Watch</Button>
              <Button onClick={() => patch({ verification_status: 'VERIFIED' })} title="You opened the source and confirmed it is real"><Check size={13} />I checked it</Button>
              <Button variant="danger" onClick={() => patch({ verification_status: 'REJECTED' })}><X size={13} />Not genuine</Button>
              <Button variant="ghost" onClick={() => patch({ sales_stage: 'ARCHIVED' })}><Archive size={13} />Archive</Button>
            </div>
            <ErrorNote error={err} />
          </Section>

          <Section title="Notes">
            <div className="flex gap-2"><input className="flex-1" placeholder="Add a note…" value={note} onChange={e => setNote(e.target.value)} onKeyDown={e => e.key === 'Enter' && addNote()} /><Button onClick={addNote}>Add</Button></div>
            <ul className="mt-2 flex flex-col gap-1.5">{l.notes?.map(n => <li key={n.id}><span className="text-[11px] text-muted">{ago(n.ts)} · </span>{n.text}</li>)}</ul>
          </Section>

          <details className="group rounded-lg border border-line">
            <summary className="flex cursor-pointer items-center justify-between px-3 py-2 text-muted"><span>Technical details (scores, evidence, history)</span><ChevronDown size={14} className="transition group-open:rotate-180" /></summary>
            <div className="flex flex-col gap-3 border-t border-line px-3 py-3 text-[12px]">
              <div>Suitability score: <b>{l.score_override ?? l.score}</b>{l.score_override != null && ` (manual; computed ${l.score}: ${l.override_reason})`}
                <div className="mt-1 flex flex-wrap gap-1.5">{Object.entries(l.score_breakdown).map(([k, v]) => <Badge key={k}>{k}: {Array.isArray(v) ? v.join(', ') : String(v)}</Badge>)}</div></div>
              <div>Buying intent: {l.buying_intent} · Personal fit: {l.personal_fit} · Agency fit: {l.agency_fit}</div>
              <div>Found by: {l.agents.join(', ')}</div>
              {l.missing_info.length > 0 && <div>Missing: {l.missing_info.join('; ')}</div>}
              {l.evidence?.map(e => <div key={e.id} className="rounded bg-raised px-2 py-1">“{e.quote}” — {e.provider}, {e.task_id}</div>)}
              <ul className="text-muted">{l.history?.map(h => <li key={h.id}>{new Date(h.ts).toLocaleString()} · {h.action}</li>)}</ul>
            </div>
          </details>
        </div>
      </>}
    </aside>
  </div>
}

const Section = ({ title, children }: { title: string; children: React.ReactNode }) =>
  <section><h3 className="mb-2 text-[12px] font-semibold tracking-wide text-muted uppercase">{title}</h3>{children}</section>
