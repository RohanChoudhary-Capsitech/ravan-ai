import { useState } from 'react'
import { ChevronLeft, ChevronRight, KanbanSquare } from 'lucide-react'
import { api, type Lead } from '../lib/api'
import { SALES_FLOW, STAGE } from '../lib/terms'
import { ErrorNote, Empty, useFetch } from '../components/ui'
import { ClientDrawer, PriorityDot, clientName } from '../components/client'
import { PageHeader, href } from '../App'

export default function SalesProgress() {
  const leads = useFetch<Lead[]>('/api/leads?sort=newest')
  const [err, setErr] = useState<string | null>(null)
  const [open, setOpen] = useState<number | null>(null)
  const [drag, setDrag] = useState<number | null>(null)
  const all = leads.data ?? []
  const fresh = all.filter(l => l.sales_stage === 'DISCOVERED' && l.priority !== 'closed').length

  async function move(id: number, stage: string) {
    setErr(null)
    try { await api.patch(`/api/leads/${id}`, { sales_stage: stage }); leads.reload() } catch (e) { setErr((e as Error).message) }
  }

  return <div className="pb-10">
    <PageHeader title="Sales Progress" subtitle="Track every client from shortlist to signed project. Drag a card, or use the arrows, to move it."
      actions={<a href={href('clients', { stage: 'DISCOVERED' })} className="text-[13px] text-accent">{fresh} new client{fresh === 1 ? '' : 's'} not yet shortlisted →</a>} />
    <div className="px-8"><ErrorNote error={err ?? leads.error} /></div>
    {leads.data && !all.some(l => (SALES_FLOW as readonly string[]).includes(l.sales_stage)) &&
      <div className="px-8"><Empty icon={<KanbanSquare size={28} />} title="No clients in progress yet">Open a client and press <b>Shortlist</b> to start tracking it here.</Empty></div>}
    <div className="flex gap-3 overflow-x-auto px-8 pb-4">
      {SALES_FLOW.map((stage, i) => {
        const col = all.filter(l => l.sales_stage === stage)
        return <section key={stage} aria-label={STAGE[stage]} onDragOver={e => e.preventDefault()}
          onDrop={() => { if (drag != null) move(drag, stage); setDrag(null) }}
          className={`flex w-64 shrink-0 flex-col rounded-xl border bg-surface ${drag != null ? 'border-primary/50' : 'border-line'}`}>
          <header className="flex items-center justify-between border-b border-line px-3 py-2.5">
            <h2 className={`text-[13px] font-semibold ${stage === 'WON' ? 'text-ok' : stage === 'LOST' ? 'text-muted' : ''}`}>{STAGE[stage]}</h2>
            <span className="rounded-full bg-raised px-2 text-[12px] text-muted">{col.length}</span>
          </header>
          <ul className="flex min-h-24 flex-col gap-2 p-2">
            {col.map(l => <li key={l.id} draggable onDragStart={() => setDrag(l.id)} onDragEnd={() => setDrag(null)}
              className="cursor-grab rounded-lg border border-line bg-raised p-2.5 text-[12px] active:cursor-grabbing">
              <button className="w-full text-left" onClick={() => setOpen(l.id)}>
                <div className="font-medium">{clientName(l)}</div>
                <div className="mt-0.5 line-clamp-2 text-muted">{l.title}</div>
                <div className="mt-1.5 flex items-center justify-between"><PriorityDot p={l.priority} />{l.follow_up_on && <span className="text-[11px] text-warn">Follow up {l.follow_up_on}</span>}</div>
              </button>
              <div className="mt-2 flex justify-between">
                <button aria-label={`Move ${clientName(l)} back`} disabled={i === 0} onClick={() => move(l.id, SALES_FLOW[i - 1])} className="rounded p-0.5 text-muted hover:bg-surface hover:text-text disabled:opacity-30"><ChevronLeft size={15} /></button>
                <button aria-label={`Move ${clientName(l)} forward`} disabled={i === SALES_FLOW.length - 1} onClick={() => move(l.id, SALES_FLOW[i + 1])} className="rounded p-0.5 text-muted hover:bg-surface hover:text-text disabled:opacity-30"><ChevronRight size={15} /></button>
              </div>
            </li>)}
          </ul>
        </section>
      })}
    </div>
    {open != null && <ClientDrawer id={open} onClose={() => setOpen(null)} onChange={leads.reload} />}
  </div>
}
