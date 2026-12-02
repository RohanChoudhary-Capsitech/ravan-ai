# Testing

## Run
```powershell
cd "D:\RAVAN AI\backend"; ..\.venv\Scripts\python -m pytest -q
cd "D:\RAVAN AI\frontend"; npm run build   # type-check + production build
cd "D:\RAVAN AI\frontend"; npm run test:ui # build + Playwright UI tests (about 10 s after the build)
```
On a fresh clone 2 backend tests are skipped: they read `docs/research/COMMUNITY_LEADS.json`, real prospect data that is deliberately not in git.

## UI tests (frontend/e2e, Playwright, 12 tests)
`npm run test:ui` builds the frontend and starts the real backend on port 8766 with a brand-new database in the system temp folder, `RAVAN_SCHEDULER=0`, and `RAVAN_FIXTURE_AGENT=1`, which replaces every real agent with `backend/tests/fake_agent.py`. No AI runs, no quota is used, and `data/ravan.db` is never opened. The tests drive the installed Microsoft Edge (`channel: 'msedge'`), so no browser download is needed.
- `app.spec.ts` (in order, sharing seeded data): dashboard counts and the stated-budget-only value; "Found by" labels, the Found-by filter and chip; client panel quote, message draft from profile facts, mark as contacted, Escape closes; a full search from Start to "See clients"; a weekly repeating search saved and paused; combining two duplicate clients; Back up now; dark theme and Advanced view remembered after reload; every business page loads. Any JavaScript or console error fails the test.
- `terms.spec.ts`: plain-language failure messages (never raw errors), money formatting, every topic preset covers every search kind.
Checked that the tests catch regressions: removing the "Found by" label made the filter test fail.

## Business View (tests/test_business.py, 16 tests)
Budget parsing (explicit amounts only), priority gates, the known value never guessing, team search with real stage events, search grouping, "research unavailable" (503), settings, recommended actions (deadline, follow-up), report and CSV with no technical fields, drafts that use only profile facts, and 40 parallel dashboard requests.
The team-search test pins `providers=["fake"]` so it can never launch a real agent.

## What is covered (backend core, 22 tests)
- URL canonicalisation (tracking parameters, `www`, Discourse slugs, Bluesky AT-URI and web URL, idempotence).
- Deterministic qualification: a good lead scores high; each hard gate (expired, no evidence, unpaid, stale) caps the score at 20 even when the model judged high; nothing is ever auto-VERIFIED.
- Idempotent ingest, cross-agent merge that preserves attribution and evidence, cross-source duplicate *candidates*.
- Legacy Global Lead Report Standard v1.0 import against the real `docs/research/COMMUNITY_LEADS.json`.
- API: untrusted Host rejected, profile round-trip, lead review actions (an override needs a reason; audit recorded), import idempotency, mock isolation.
- Runner with a **real subprocess** (`tests/fake_agent.py`): success with the prompt correctly rendered, a live SSE replay, cancellation that kills the process, and garbage output that fails honestly.

`fake_agent.py` output is labelled "TEST FIXTURE - not real" and only exists in temporary test databases.

## Manual end-to-end checks (Phase 1)
Recorded in `DEVELOPMENT_STATUS.md`: a real Claude task started from the UI, process verified with `tasklist`, results ingested and reviewed in the Leads drawer.

## Not yet covered
Advanced-view pages (Research runs, Agents, Leads) and Sales board drag-and-drop have no UI tests yet. Restoring a backup and the second-AI check are covered by backend tests only.
