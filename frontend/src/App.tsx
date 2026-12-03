import { useEffect, useState } from 'react'
import { BarChart3, Bot, Briefcase, FileInput, FlaskConical, Gauge, History, KanbanSquare, LayoutDashboard, ListChecks, Moon, Search, Sun, Table2, Users, Wrench } from 'lucide-react'
import Dashboard from './pages/Dashboard'
import FindClients from './pages/FindClients'
import Clients from './pages/Clients'
import SearchHistory from './pages/SearchHistory'
import Usage from './pages/Usage'
import SalesProgress from './pages/SalesProgress'
import Reports from './pages/Reports'
import Onboarding from './pages/Onboarding'
import Research from './pages/Research'
import Leads from './pages/Leads'
import Agents from './pages/Agents'
import SettingsPage from './pages/Settings'
import { api, type AppSettings } from './lib/api'

const BUSINESS = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'find', label: 'Find Clients', icon: Search },
  { id: 'searches', label: 'Search History', icon: History },
  { id: 'clients', label: 'Clients', icon: Users },
  { id: 'sales', label: 'Sales Progress', icon: KanbanSquare },
  { id: 'reports', label: 'Reports', icon: BarChart3 },
  { id: 'usage', label: 'AI Usage', icon: Gauge },
  { id: 'profile', label: 'Business Profile', icon: Briefcase },
] as const
const ADVANCED = [
  { id: 'tasks', label: 'Research Runs & Logs', icon: ListChecks },
  { id: 'custom', label: 'Custom Research', icon: FlaskConical },
  { id: 'agents', label: 'AI Research Team', icon: Bot },
  { id: 'leads', label: 'Lead Data Table', icon: Table2 },
  { id: 'import', label: 'Import Reports', icon: FileInput },
] as const

export type Route = (typeof BUSINESS)[number]['id'] | (typeof ADVANCED)[number]['id']
const ALL = [...BUSINESS, ...ADVANCED].map(n => n.id) as string[]

function parse() {
  const [path, qs] = location.hash.replace(/^#\/?/, '').split('?')
  const [page, arg] = path.split('/')
  return { page: (ALL.includes(page) ? page : 'dashboard') as Route, arg, query: new URLSearchParams(qs ?? '') }
}
export const go = (page: Route, arg?: string | number, query?: Record<string, string>) => {
  location.hash = `/${page}${arg != null ? '/' + arg : ''}${query ? '?' + new URLSearchParams(query) : ''}`
}
export const href = (page: Route, query?: Record<string, string>) => `#/${page}${query ? '?' + new URLSearchParams(query) : ''}`

const store = { get: (k: string, d: string) => { try { return localStorage.getItem(k) ?? d } catch { return d } },
  set: (k: string, v: string) => { try { localStorage.setItem(k, v) } catch { /* private mode */ } } }

export default function App() {
  const [route, setRoute] = useState(parse)
  // new key: the white-and-blue design is the default even for people who had the old dark theme saved
  const [theme, setTheme] = useState(() => store.get('theme-v2', 'light'))
  const [advanced, setAdvanced] = useState(() => store.get('view', 'business') === 'advanced')
  const [settings, setSettings] = useState<AppSettings | null>(null)
  useEffect(() => { const f = () => setRoute(parse()); addEventListener('hashchange', f); return () => removeEventListener('hashchange', f) }, [])
  useEffect(() => { document.documentElement.dataset.theme = theme; store.set('theme-v2', theme) }, [theme])
  useEffect(() => { store.set('view', advanced ? 'advanced' : 'business') }, [advanced])
  useEffect(() => { api.get<AppSettings>('/api/settings').then(setSettings).catch(() => setSettings({ work_mode: 'both', onboarded: true })) }, [])

  if (!settings) return null
  if (!settings.onboarded) return <Onboarding onDone={s => { setSettings(s); go('find') }} />
  const isAdvancedPage = ADVANCED.some(n => n.id === route.page)

  const NavItem = ({ n }: { n: { id: string; label: string; icon: typeof Search } }) => {
    const active = route.page === n.id
    return <li><a href={`#/${n.id}`} aria-current={active ? 'page' : undefined}
      className={`flex items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] ${active ? 'bg-primary/10 font-semibold text-accent' : 'text-muted hover:bg-raised hover:text-text'}`}>
      <n.icon size={16} className={active ? 'text-accent' : ''} />{n.label}</a></li>
  }

  return (
    <div className="flex h-full">
      <nav aria-label="Main" className="flex w-60 shrink-0 flex-col border-r border-line bg-side print:hidden">
        <a href="#/dashboard" className="flex items-center gap-2.5 px-4 py-4">
          <img src="/ravan.svg" alt="" className="h-8 w-8" />
          <div>
            <div className="text-[15px] font-bold tracking-[0.18em]">RAVAN<span className="text-primary"> AI</span></div>
            <div className="text-[10px] text-muted">Beyond leads. Ahead of demand.</div>
          </div>
        </a>
        <ul className="flex flex-col gap-0.5 px-2">{BUSINESS.map(n => <NavItem key={n.id} n={n} />)}</ul>
        {advanced && <>
          <div className="mt-5 mb-1 flex items-center gap-1.5 px-4 text-[10px] font-semibold tracking-wider text-muted uppercase"><Wrench size={11} />Agent operations</div>
          <ul className="flex flex-col gap-0.5 px-2">{ADVANCED.map(n => <NavItem key={n.id} n={n} />)}</ul>
        </>}
        <div className="mt-auto flex flex-col gap-2 border-t border-line px-4 py-3">
          <label className="flex cursor-pointer items-center justify-between text-[12px] text-muted" title="Shows technical tools: research logs, agent status, raw data and imports.">
            Advanced view
            <input type="checkbox" role="switch" aria-label="Advanced view" checked={advanced} className="h-4 w-4 accent-primary"
              onChange={e => { setAdvanced(e.target.checked); if (!e.target.checked && isAdvancedPage) go('dashboard') }} />
          </label>
          <div className="flex items-center justify-between text-[11px] text-muted">
            <span title="All your data stays on this computer.">Private · runs on this PC</span>
            <button aria-label={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'} className="rounded p-1 hover:bg-raised" onClick={() => setTheme(t => t === 'dark' ? 'light' : 'dark')}>
              {theme === 'dark' ? <Sun size={14} /> : <Moon size={14} />}
            </button>
          </div>
        </div>
      </nav>
      <main className="min-w-0 flex-1 overflow-y-auto">
        {route.page === 'dashboard' && <Dashboard />}
        {route.page === 'find' && <FindClients engine={route.arg} />}
        {route.page === 'searches' && <SearchHistory />}
        {route.page === 'clients' && <Clients leadId={route.arg ? Number(route.arg) : undefined} query={route.query} />}
        {route.page === 'sales' && <SalesProgress />}
        {route.page === 'reports' && <Reports />}
        {route.page === 'usage' && <Usage />}
        {route.page === 'profile' && <SettingsPage settings={settings} onSettings={setSettings} />}
        {route.page === 'tasks' && <Research engine={null} taskId={route.arg} />}
        {route.page === 'custom' && <Research engine={(route.arg as 'client_hunter') ?? 'client_hunter'} />}
        {route.page === 'agents' && <Agents />}
        {route.page === 'leads' && <Leads leadId={route.arg ? Number(route.arg) : undefined} />}
        {route.page === 'import' && <SettingsPage importOnly />}
      </main>
    </div>
  )
}

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: React.ReactNode }) {
  return <header className="flex flex-wrap items-end justify-between gap-3 px-8 pt-7 pb-5">
    <div><h1 className="text-2xl font-bold tracking-tight">{title}</h1>{subtitle && <p className="mt-1 max-w-2xl text-[13px] text-muted">{subtitle}</p>}</div>
    {actions}
  </header>
}
