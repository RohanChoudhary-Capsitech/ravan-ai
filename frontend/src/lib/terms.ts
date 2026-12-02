// Plain business language for everything a non-technical user sees.
// Technical names stay in the API and in Advanced view.

export const TYPE: Record<string, { label: string; short: string; help: string }> = {
  ACTIVE_REQUIREMENT: { label: 'Needs services now', short: 'Needs services now', help: 'This client has publicly asked for a service you offer.' },
  EMERGING_SIGNAL: { label: 'Future business opportunity', short: 'Future opportunity', help: 'Something happened (funding, a launch, an expansion) that may lead to work later. They have not asked yet.' },
  ICP_PROSPECT: { label: 'Potential customer', short: 'Potential customer', help: 'Matches the kind of client you want, but has not asked for anything yet.' },
}

export const CHECK: Record<string, { label: string; help: string }> = {
  VERIFIED: { label: 'Checked by you', help: 'You confirmed this opportunity yourself.' },
  PARTIALLY_VERIFIED: { label: 'Source confirmed', help: 'The original post was found and quoted, with a date. You have not checked it yourself yet.' },
  UNVERIFIED: { label: 'Not yet checked', help: 'Some details (like the date or a quote from the source) are missing. Check the source before acting.' },
  REJECTED: { label: 'Not genuine', help: 'Marked as not a real or suitable opportunity.' },
}

export const FIT: Record<string, string> = {
  PERSONAL: 'Suits you personally', AGENCY: 'Suits your agency', BOTH: 'Suits you or your agency', NEEDS_REVIEW: 'Suitability unclear',
}

export const STAGE: Record<string, string> = {
  DISCOVERED: 'New', SHORTLISTED: 'Shortlisted', CONTACTED: 'Contacted', REPLIED: 'Replied', MEETING: 'Meeting',
  NEGOTIATION: 'Negotiating', WON: 'Won', LOST: 'Lost', ARCHIVED: 'Archived',
}
export const SALES_FLOW = ['SHORTLISTED', 'CONTACTED', 'REPLIED', 'MEETING', 'NEGOTIATION', 'WON', 'LOST'] as const

export const PRIORITY: Record<string, { label: string; tone: 'bad' | 'warn' | 'muted' | 'ok' }> = {
  high: { label: 'High priority', tone: 'ok' }, medium: { label: 'Medium priority', tone: 'warn' },
  low: { label: 'Low priority', tone: 'muted' }, closed: { label: 'Closed', tone: 'muted' },
}

// Research stages are written by the backend at real step boundaries (see runner.py).
export const RESEARCH_STAGE: Record<string, string> = {
  queued: 'Getting ready…',
  searching: 'Searching for potential clients and reading their requirements…',
  checking: 'Checking whether the opportunities are genuine…',
  organising: 'Removing duplicate clients and identifying the best opportunities…',
  done: 'Finished',
}

export const RESEARCHER: Record<string, string> = {
  claude: 'Claude researcher', codex: 'Codex researcher', antigravity: 'Antigravity researcher', manual: 'Imported report',
}

// Short names for "Found by" labels on clients
export const AGENT_SHORT: Record<string, string> = { claude: 'Claude', codex: 'Codex', antigravity: 'Antigravity', manual: 'Imported', you: 'You' }

// Result of RAVAN opening the source page itself and looking for the AI's quote (backend quotecheck.py)
export const QUOTE: Record<string, { label: string; tone: 'ok' | 'warn' | 'bad' | 'muted'; help: string }> = {
  match: { label: 'Quote found on the page', tone: 'ok', help: 'RAVAN opened the original page and found these exact words.' },
  partial: { label: 'Similar words found', tone: 'warn', help: 'Most of the words are on the page, but not exactly as quoted. The AI may have paraphrased. Read the source.' },
  not_found: { label: 'Quote NOT found on the page', tone: 'bad', help: 'The page loaded but these words are not on it. The AI may have made it up, or the post was edited. Check before acting.' },
  cannot_check: { label: 'Could not check automatically', tone: 'muted', help: 'The site blocks automatic reading, needs a login, or is a scanned or locked PDF. Open the source yourself.' },
}

// A different AI researcher re-checked the lead from scratch (backend verify.py). Never the owner's "Checked by you".
export const SECOND: Record<string, { label: string; tone: 'ok' | 'bad' | 'muted'; help: string }> = {
  confirmed: { label: 'Confirmed by a second AI', tone: 'ok', help: 'Another AI researcher, which did not find this client, opened the source itself and found it genuine and still open.' },
  disputed: { label: 'Second AI disagrees', tone: 'bad', help: 'Another AI researcher checked this client and thinks it is not genuine, expired or unsuitable. Read its reason before acting.' },
  inconclusive: { label: 'Second AI could not decide', tone: 'muted', help: 'Another AI researcher could not reach the source or could not tell. Check the source yourself.' },
}

export const SEARCH_KIND: Record<string, { title: string; desc: string }> = {
  client_hunter: { title: 'Find Clients Now', desc: 'Find businesses and people publicly asking for a developer or studio right now.' },
  lead_generator: { title: 'Find Potential Customers', desc: 'Find businesses that fit your ideal client, even if they have not asked yet.' },
  opportunity_radar: { title: 'Discover Future Opportunities', desc: 'Spot funding, launches and expansions that may create work soon.' },
}

export function plainProblem(p: string | null | undefined): string {
  if (!p) return 'Research temporarily unavailable.'
  const s = p.toLowerCase()
  if (s.includes('usage limit')) return 'The AI service has reached its usage limit for now. Try again in a few hours.'
  if (s.includes('timeout')) return 'This search took too long and was stopped. Try a narrower search.'
  if (s.includes('no research performed') || s.includes('web tool')) return 'This researcher could not access the web, so no search was done.'
  if (s.includes('cancelled')) return 'The search was stopped.'
  if (s.includes('interrupted') || s.includes('server stopped')) return 'The app was closed while searching. Start the search again.'
  if (s.includes('not installed')) return 'This researcher is not installed on this computer.'
  return 'Research temporarily unavailable. Technical details are in Advanced view.'
}

export const money = (n: number, cur: string) => {
  try { return new Intl.NumberFormat(undefined, { style: 'currency', currency: cur, maximumFractionDigits: 0 }).format(n) }
  catch { return `${cur} ${Math.round(n).toLocaleString()}` }
}

export const PRESETS: { id: string; label: string; objective: Record<string, string> }[] = [
  { id: 'gamedev', label: 'Game development', objective: {
    client_hunter: 'Find people and organisations looking to hire a game developer or game studio for paid work, and open tenders for game development. Exclude Upwork, unpaid and full-time jobs.',
    lead_generator: 'Find companies that could benefit from outsourcing game development, such as small publishers and brands planning games, and explain the evidence for each.',
    opportunity_radar: 'Find game studios and publishers that announced funding, new projects or expansion in the last 60 days that could create demand for outside game development.' } },
  { id: 'mobile', label: 'Mobile games', objective: {
    client_hunter: 'Find paid requests for mobile game development (iOS/Android, Unity or Godot), including prototypes and live-game support. Exclude Upwork, unpaid and full-time jobs.',
    lead_generator: 'Find companies that could benefit from a mobile game or playable ad, such as consumer brands and app companies, with evidence.',
    opportunity_radar: 'Find mobile game companies that recently raised money, launched titles or announced expansion that could need extra development capacity.' } },
  { id: 'porting', label: 'Game porting', objective: {
    client_hunter: 'Find studios or publishers looking for a porting partner (console, PC, mobile or web) or porting engineers on contract.',
    lead_generator: 'Find publishers and indie studios with successful PC or mobile games not yet on other platforms, who may need porting.',
    opportunity_radar: 'Find announcements of games coming to new platforms (Switch, PlayStation, Xbox, mobile, Steam) where the developer may need porting help.' } },
  { id: 'gamification', label: 'Gamification', objective: {
    client_hunter: 'Find paid requests and public tenders for gamification, serious games or educational games.',
    lead_generator: 'Find EdTech companies, corporate training providers and HR platforms that could benefit from gamification or educational games, with evidence.',
    opportunity_radar: 'Find education, training and health organisations that announced funding or programmes likely to need gamified or serious-game development.' } },
  { id: 'partners', label: 'Agency partnerships', objective: {
    client_hunter: 'Find studios and agencies looking for a co-development partner, white-label developer or staff augmentation for game projects.',
    lead_generator: 'Find marketing, software and creative agencies that sell interactive or game work to clients but may lack in-house game developers.',
    opportunity_radar: 'Find agencies and studios that recently won large projects, expanded or hired heavily, which may need a development partner.' } },
]
