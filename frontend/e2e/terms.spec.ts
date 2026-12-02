import { expect, test } from '@playwright/test'
import { PRESETS, SEARCH_KIND, money, plainProblem } from '../src/lib/terms'

// Plain functions; no browser needed.
test('technical failures become plain language', () => {
  expect(plainProblem('Codex usage limit reached')).toMatch(/usage limit/)
  expect(plainProblem('timeout after 900s')).toMatch(/took too long/)
  expect(plainProblem('no research performed: web tool failed')).toMatch(/could not access the web/)
  expect(plainProblem('provider not installed')).toMatch(/not installed/)
  expect(plainProblem(null)).toBe('Research temporarily unavailable.')
  expect(plainProblem('Traceback: KeyError')).not.toMatch(/Traceback/)  // never shows raw errors
})

test('money formats known currencies and survives unknown codes', () => {
  expect(money(5000, 'USD')).toMatch(/5,000/)
  expect(money(1234.6, 'XYZ1')).toBe('XYZ1 1,235')
})

test('every topic preset has a description for every search kind', () => {
  for (const p of PRESETS) for (const k of Object.keys(SEARCH_KIND)) expect(p.objective[k]?.length).toBeGreaterThan(20)
})
