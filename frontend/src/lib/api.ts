export type QuoteCheck = 'match' | 'partial' | 'not_found' | 'cannot_check'
export type Level = 'high' | 'medium' | 'low' | 'none' | 'unknown'
export interface Lead {
  id: number; canonical_url: string; opportunity_type: string; title: string; company: string | null; buyer: string | null
  industry: string | null; country: string | null; website: string | null; service: string | null; description: string | null
  budget_text: string | null; source_platform: string | null; source_url: string; publication_date: string | null
  deadline: string | null; buying_intent: Level; personal_fit: Level; agency_fit: Level; fulfillment: string
  verification_status: string; opportunity_state: string; sales_stage: string; qualification_reason: string | null
  signal_explanation: string | null; alternative_explanations: string | null; contact_channels: string[]
  red_flags: string[]; missing_info: string[]; next_action: string | null; score: number | null
  score_breakdown: Record<string, unknown>; score_override: number | null; override_reason: string | null
  agents: string[]; quote_checks?: string | null
  platform: 'android' | 'ios' | 'both' | 'other' | 'unknown' | null; genre: string | null; engine: string | null; project_size: 'small' | 'medium' | 'large' | 'unknown' | null
  second_check: 'confirmed' | 'disputed' | 'inconclusive' | null; second_check_detail: string | null; second_check_by: string | null; second_check_at: string | null; second_check_task: string | null
  last_verified: string | null; is_mock: number; created_at: string; updated_at: string
  priority: 'high' | 'medium' | 'low' | 'closed'; follow_up_on: string | null; outreach_draft: string | null
  evidence?: { id: number; source_url: string; quote: string; paid_evidence: string | null; provider: string; task_id: string; captured_at: string
    check_status: QuoteCheck | null; check_detail: string | null; checked_at: string | null }[]
  notes?: { id: number; ts: string; text: string }[]
  duplicates?: { id: number; lead_id: number; other_lead_id: number; other_title: string; reason: string }[]
  history?: { id: number; ts: string; action: string; detail: Record<string, unknown> }[]
}
export interface TaskEvent { id: number; ts: string; level: string; message: string }
export interface Task {
  id: string; objective: string; engine: string; provider: string; profile_scope: string; allowed_sources: string[]
  freshness_days: number; timeout_s: number; status: string; pid: number | null; created_at: string
  started_at: string | null; finished_at: string | null; failure_reason: string | null; run_dir: string | null
  stats: Record<string, any>; events?: TaskEvent[]; leads?: { id: number; title: string; opportunity_type: string; score: number }[]
  rejections?: { source_url: string | null; reason: string }[]
}
export interface Agent {
  id: string; name: string; executable: string | null; installed: boolean; version: string | null
  authenticated: boolean | null; auth_detail: string | null
  capabilities: { non_interactive: boolean; web_research: string; structured_output: boolean; cancellable: boolean; checks_only?: boolean; notes: string[] }
  last_task: { id: string; status: string; finished_at: string; failure_reason: string | null } | null
}
export interface Researcher {
  task_id: string; provider: string; status: string; stage: string | null; found: number | null; already_known: number | null
  excluded: number | null; duration_s: number | null; started_at: string | null; problem: string | null; web_searches?: number
}
export interface Search {
  id: string; objective: string; engine: string; created_at: string; status: 'running' | 'done' | 'failed'; campaign: string | null
  researchers: Researcher[]; new_clients: number; sources_searched: string[]; sources_unavailable: string[]
}
export interface Campaign {
  id: number; name: string; engine: string; objective: string; every_days: number; enabled: boolean
  last_run_at: string | null; next_run_at: string | null; running: boolean; last_search_id: string | null
  collection: string | null; playbook: string | null
}
export interface Action { kind: 'deadline' | 'contact' | 'follow_up' | 'update' | 'research'; lead_id: number; title: string; company: string | null; why: string; priority: string }
export interface AppSettings { work_mode: 'personal' | 'agency' | 'both'; onboarded: boolean; allow_rev_share?: boolean; paused_agents?: string[] }

export interface Profile {
  display_name: string; summary: string; services: string[]; skills: string[]; technologies: string[]; portfolio: string[]
  capacity: string; availability: string; min_budget: string; target_industries: string[]; target_countries: string[]
  excluded: string[]; outreach_style: string
}

async function req<T>(method: string, url: string, body?: unknown): Promise<T> {
  const r = await fetch(url, { method, headers: body ? { 'Content-Type': 'application/json' } : {}, body: body ? JSON.stringify(body) : undefined })
  if (!r.ok) {
    let msg = `${r.status} ${r.statusText}`
    try { const j = await r.json(); msg = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail) } catch { /* keep status */ }
    throw new Error(msg)
  }
  return (r.status === 204 ? null : r.json()) as T
}
export const api = {
  get: <T,>(u: string) => req<T>('GET', u),
  post: <T,>(u: string, b?: unknown) => req<T>('POST', u, b ?? {}),
  put: <T,>(u: string, b: unknown) => req<T>('PUT', u, b),
  patch: <T,>(u: string, b: unknown) => req<T>('PATCH', u, b),
  del: (u: string) => req<null>('DELETE', u),
}
