import { History } from 'lucide-react'
import { Empty, ErrorNote } from '../components/ui'
import { SearchCard, useSearches } from '../components/search'
import { PageHeader } from '../App'

const day = (iso: string) => new Date(iso).toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })

export default function SearchHistory() {
  const searches = useSearches(1000)
  const groups: [string, NonNullable<typeof searches.data>][] = []
  for (const s of searches.data ?? []) {
    const d = day(s.created_at)
    if (groups.at(-1)?.[0] === d) groups.at(-1)![1].push(s); else groups.push([d, [s]])
  }
  return <div className="mx-auto max-w-6xl pb-10">
    <PageHeader title="Search History" subtitle="Every search RAVAN has run, newest first. Open one to see the clients it found." />
    <div className="flex flex-col gap-6 px-8">
      <ErrorNote error={searches.error} />
      {searches.data?.length === 0 && <Empty icon={<History size={28} />} title="No searches yet">
        Start one on the <a className="text-accent underline" href="#/find">Find Clients</a> page.</Empty>}
      {groups.map(([d, list]) => <section key={d} aria-label={d} className="flex flex-col gap-2">
        <h2 className="text-[13px] font-semibold text-muted">{d} · {list.length} search{list.length === 1 ? '' : 'es'}</h2>
        {list.map(s => <SearchCard key={s.id} s={s} />)}
      </section>)}
    </div>
  </div>
}
