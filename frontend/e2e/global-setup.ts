import type { FullConfig } from '@playwright/test'

/** Seeds the throwaway test database through the public API. Every lead is clearly a test fixture. */
const opp = (url: string, company: string, over: Record<string, unknown> = {}) => ({
  opportunity_type: 'ACTIVE_REQUIREMENT', title: `TEST FIXTURE: Unity work for ${company}`, company, buyer: null,
  industry: 'Games', country: 'Testland', website: null, service: 'Unity development', description: 'Test fixture, not real.',
  budget_text: null, source_url: url, source_platform: 'test', publication_date: new Date().toISOString().slice(0, 10),
  deadline: null, evidence_quote: `test fixture quote for ${company}`, paid_evidence: 'paid', buying_intent: 'high',
  personal_fit: 'high', agency_fit: 'medium', fit_reason: 'They are paying for Unity work and you build Unity games.',
  signal_explanation: null, alternative_explanations: null, contact_channels: ['test@fixture.invalid'], red_flags: [],
  missing_information: [], recommended_next_action: 'Reply to the post.', ...over,
})
const report = (...opportunities: unknown[]) =>
  ({ opportunities, rejected: [], queries_executed: ['fixture'], sources_searched: [], access_limitations: [], notes: 'UI test seed' })

export default async function globalSetup(config: FullConfig) {
  const base = config.projects[0].use.baseURL!
  const call = async (method: string, path: string, body?: unknown) => {
    const r = await fetch(base + path, { method, headers: { 'Content-Type': 'application/json' }, body: body && JSON.stringify(body) })
    if (!r.ok) throw new Error(`${method} ${path}: ${r.status} ${await r.text()}`)
    return r.json()
  }
  await call('PUT', '/api/settings', { work_mode: 'both', onboarded: true })
  await call('PUT', '/api/profiles/personal', { display_name: 'Test Owner', services: ['Unity development'] })
  await call('POST', '/api/import?provider=codex', report(
    opp('https://fixture.invalid/codex-a', 'Alpha Games', { budget_text: 'USD 5000', deadline: '2099-01-31' }),
    opp('https://fixture.invalid/dup-1', 'Dupli Studio')))
  await call('POST', '/api/import?provider=claude', report(
    opp('https://fixture.invalid/claude-b', 'Beta Labs'),
    opp('https://fixture.invalid/dup-2', 'Dupli Studio', { title: 'TEST FIXTURE: second post by Dupli Studio' })))
}
