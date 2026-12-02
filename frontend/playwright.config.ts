import { defineConfig } from '@playwright/test'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

// UI tests run the real app (built frontend + FastAPI) on its own port with a brand-new, throwaway
// database and the test fixture agent instead of Claude/Codex/Antigravity. Your data/ravan.db is never used.
const PORT = 8766
const dataDir = join(tmpdir(), `ravan-ui-test-${Date.now()}`)

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,  // one shared server and database; tests build on each other's data
  workers: 1,
  retries: 0,
  reporter: [['list']],
  globalSetup: './e2e/global-setup.ts',
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    channel: 'msedge',  // the Edge already on Windows; no browser download needed
    viewport: { width: 1360, height: 900 },
    trace: 'retain-on-failure',
  },
  webServer: {
    command: `"../.venv/Scripts/python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port ${PORT}`,
    cwd: '../backend',
    url: `http://127.0.0.1:${PORT}/api/health`,
    reuseExistingServer: false,
    timeout: 60_000,
    env: { RAVAN_DATA_DIR: dataDir, RAVAN_FIXTURE_AGENT: '1', RAVAN_SCHEDULER: '0' },
  },
})
