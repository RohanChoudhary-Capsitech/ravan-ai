import { expect, test, type Page } from '@playwright/test'

// Smoke tests of the Business View against a throwaway database (see playwright.config.ts).
// Tests run in order and share data: 4 seeded fixture leads (2 by "codex", 2 by "claude").

const errors: string[] = []
test.beforeEach(async ({ page }) => {
  page.on('pageerror', e => errors.push(`${page.url()}: ${e.message}`))
  page.on('console', m => { if (m.type() === 'error') errors.push(`${page.url()}: ${m.text()}`) })
})
test.afterEach(() => { expect(errors, 'no JavaScript errors on the page').toEqual([]); errors.length = 0 })

const card = (page: Page, company: string) => page.locator('article').filter({ hasText: company })

test('dashboard shows real counts from the database', async ({ page }) => {
  await page.goto('/#/dashboard')
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Find clients')
  const total = page.getByRole('link').filter({ hasText: 'Total potential clients' })
  await expect(total).toContainText('4')
  // only the budget a client stated; the number format follows the browser's locale
  await expect(page.getByRole('link').filter({ hasText: 'Known potential project value' })).toContainText(/5,000/)
  await total.click()
  await expect(page).toHaveURL(/#\/clients/)
})

test('clients show which AI found them, and the filter works', async ({ page }) => {
  await page.goto('/#/clients')
  await expect(page.locator('article')).toHaveCount(4)
  await expect(card(page, 'Alpha Games')).toContainText('Codex')
  await expect(card(page, 'Beta Labs')).toContainText('Claude')
  await page.getByLabel('Found by').selectOption('claude')
  await expect(page.locator('article')).toHaveCount(2)
  await expect(page.getByRole('button', { name: /Found by Claude/ })).toBeVisible()  // removable chip
  await page.getByRole('button', { name: /Found by Claude/ }).click()
  await expect(page.locator('article')).toHaveCount(4)
})

test('client panel: prepare a message and mark as contacted', async ({ page }) => {
  await page.goto('/#/clients')
  await card(page, 'Alpha Games').getByRole('button', { name: 'View details' }).click()
  const panel = page.locator('aside')
  await expect(panel.getByRole('heading', { name: 'Alpha Games' })).toBeVisible()
  await expect(panel.locator('blockquote')).toHaveText('“test fixture quote for Alpha Games”')
  await panel.getByRole('button', { name: 'Prepare a message' }).click()
  const draft = panel.getByLabel('Message draft')
  await expect(draft).toHaveValue(/I saw your request/)
  await expect(draft).toHaveValue(/Test Owner/)  // only facts from the Business Profile
  await panel.getByRole('button', { name: /mark as contacted/ }).click()
  await expect(panel.getByRole('combobox').first()).toHaveValue('CONTACTED')
  await page.keyboard.press('Escape')
  await expect(panel).toBeHidden()
  await expect(card(page, 'Alpha Games')).toContainText('Contacted')
})

test('find clients: a search runs, finishes and links to its clients', async ({ page }) => {
  await page.goto('/#/find')
  await page.getByRole('button', { name: 'Start: Find Clients Now' }).click()
  const latest = page.getByRole('region', { name: 'Searches' }).locator('div.rounded-xl').first()
  await expect(latest).toContainText(/Found 1 new client/, { timeout: 30_000 })
  await latest.getByRole('link', { name: 'See clients' }).click()
  await expect(page.locator('article')).toHaveCount(1)
  await expect(page.locator('article')).toContainText('TEST FIXTURE - not real')
})

test('repeating search can be saved and paused', async ({ page }) => {
  await page.goto('/#/find')
  await page.getByRole('button', { name: 'Mobile games' }).click()
  await page.getByLabel('Repeat this search').selectOption('7')
  await page.getByRole('button', { name: 'Start: Find Clients Now' }).click()
  const saved = page.getByRole('region', { name: 'Repeating searches' })
  await expect(saved).toContainText('Find Clients Now · Mobile games')
  await expect(saved).toContainText('Every week')
  await saved.getByRole('button', { name: 'Pause' }).click()
  await expect(saved).toContainText('Paused')
  await expect(saved.getByRole('button', { name: 'Resume' })).toBeVisible()
})

test('duplicate clients can be combined', async ({ page }) => {
  await page.goto('/#/clients')
  await expect(page.locator('article').filter({ hasText: 'Dupli Studio' })).toHaveCount(2)
  await page.locator('article').filter({ hasText: 'second post by Dupli Studio' })
    .getByRole('button', { name: 'View details' }).click()
  const panel = page.locator('aside')
  page.once('dialog', d => d.accept())
  await panel.getByRole('button', { name: 'Same client: combine into this one' }).click()
  await expect(panel.getByText('Possibly the same client')).toBeHidden()
  await expect(panel.locator('blockquote')).toHaveCount(2)  // both entries' quotes are kept
  await page.keyboard.press('Escape')
  await expect(page.locator('article').filter({ hasText: 'Dupli Studio' })).toHaveCount(1)
})

test('backups: back up now', async ({ page }) => {
  await page.goto('/#/profile')
  await page.getByRole('button', { name: 'Back up now' }).click()
  await expect(page.getByText('Backup saved.')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Restore' }).first()).toBeVisible()
})

test('theme and advanced view are remembered', async ({ page }) => {
  await page.goto('/#/dashboard')
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light')
  await page.getByRole('button', { name: 'Switch to dark theme' }).click()
  await page.getByRole('switch', { name: 'Advanced view' }).check()
  await page.reload()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  await expect(page.getByText('Agent operations')).toBeVisible()
  await page.getByRole('switch', { name: 'Advanced view' }).uncheck()
  await expect(page.getByText('Agent operations')).toBeHidden()
})

test('every business page loads without errors', async ({ page }) => {
  for (const p of ['dashboard', 'find', 'searches', 'clients', 'sales', 'reports', 'usage', 'profile']) {
    await page.goto(`/#/${p}`)
    await expect(page.getByRole('main')).not.toBeEmpty()
  }
})

test('Mobile Gaming Clients campaign: one-click search, results by type, filters, report', async ({ page }) => {
  await page.goto('/#/find')
  const panel = page.getByRole('region', { name: 'Mobile Gaming Clients' })
  for (const name of ['Find Mobile Game Clients Now', 'Find Mobile Game Studios', 'Find Publishing Partnerships',
    'Find Mobile Game Porting Projects', 'Find Future Mobile Gaming Opportunities'])
    await expect(panel.getByRole('button', { name: `Run ${name}` })).toBeVisible()
  await panel.getByRole('button', { name: 'Run Find Mobile Game Clients Now' }).click()
  await expect(panel.getByText('Last run')).toBeVisible({ timeout: 30_000 })  // finished (fixture agent)
  await expect(page.getByRole('region', { name: 'Repeating searches' })).not.toContainText('Find Mobile Game')
  await panel.getByRole('link', { name: 'Current requirements' }).click()
  await expect(page.getByRole('button', { name: /From Mobile Gaming Clients/ })).toBeVisible()
  await expect(page.locator('article')).toContainText('TEST FIXTURE - not real')
  await page.getByText('More filters').click()
  await page.getByLabel('Platform').selectOption('ios')
  await expect(page.getByText('Nothing matches these filters')).toBeVisible()  // the fixture lead states no platform
  const report = await page.request.get('/api/campaigns/report.md?collection=Mobile%20Gaming%20Clients')
  expect(await report.text()).toContain('## Source coverage')
  await page.goto('/#/dashboard')
  await expect(page.getByRole('region', { name: 'Mobile Gaming Clients' })).toBeVisible()
})

test('add a client yourself from a pasted link', async ({ page }) => {
  await page.goto('/#/clients')
  await page.getByRole('button', { name: 'Add from a link' }).click()
  await page.getByLabel('Link to the post').fill('https://www.linkedin.com/posts/e2e-founder_hiring-activity-1')
  await page.getByLabel("The post's words").fill('E2E: hiring a Godot developer for our puzzle game\nPaid, remote, Android first.')
  await page.getByRole('button', { name: 'Add client' }).click()
  const drawer = page.getByRole('dialog')
  await expect(drawer).toContainText('E2E: hiring a Godot developer for our puzzle game')
  await expect(drawer).toContainText('You')
})

test('a search can be limited to one website', async ({ page }) => {
  await page.goto('/#/find')
  await page.getByLabel('Only search these websites').fill('https://www.itch.io/jobs')
  const sent = page.waitForRequest(r => r.url().endsWith('/api/searches') && r.method() === 'POST')
  await page.getByRole('button', { name: /^Start:/ }).click()
  expect((await sent).postDataJSON().allowed_sources).toEqual(['https://www.itch.io/jobs'])
  await page.getByLabel('Only search these websites').fill('not a website')
  await page.getByRole('button', { name: /^Start:/ }).click()
  await expect(page.getByRole('alert')).toContainText('is not a website address')
  errors.splice(0, errors.length, ...errors.filter(e => !e.includes('status of 422')))  // the refusal we asked for
})

test('search history lists every search, grouped by day', async ({ page }) => {
  await page.goto('/#/find')
  await page.getByRole('link', { name: 'See all your searches' }).click()
  await expect(page.getByRole('heading', { name: 'Search History' })).toBeVisible()
  const total = (await page.request.get('/api/searches?limit=1000').then(r => r.json())).length
  expect(total).toBeGreaterThan(0)
  await expect(page.getByRole('main').locator('section > div')).toHaveCount(total)  // one card per search, none cut off
})

test('AI usage shows each researcher with its outcomes', async ({ page }) => {
  await page.goto('/#/usage')
  await expect(page.getByRole('heading', { name: 'AI Usage' })).toBeVisible()
  const card = page.getByRole('region', { name: /usage$/ }).first()  // the fixture agent ran the earlier searches
  await expect(card.getByText('Finished', { exact: true }).first()).toBeVisible()
  await expect(card.getByRole('img', { name: /searches per day/ })).toBeVisible()
  await page.getByLabel('Period').selectOption('0')
  await expect(card).toBeVisible()
})

test('business profile shows each researcher sign-in state', async ({ page }) => {
  await page.goto('/#/profile')
  const row = page.getByRole('listitem').filter({ hasText: 'Use Codex' })
  await expect(row).toContainText('Not installed on this computer')  // the UI tests run with only the fixture agent
})
