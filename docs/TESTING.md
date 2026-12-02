# Testing

## Run
```powershell
cd "D:\RAVAN AI\backend"; ..\.venv\Scripts\python -m pytest -q
cd "D:\RAVAN AI\frontend"; npm run build   # type-check + production build
```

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
Frontend unit tests (Vitest) and Playwright UI tests: backlog B-11. The UI was checked manually in the in-app browser.
