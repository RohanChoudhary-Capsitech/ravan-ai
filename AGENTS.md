# Instructions for AI agents working on RAVAN AI
(Codex reads this file; CLAUDE.md and GEMINI.md point here.)

## What this is
A local-first personal business-development app: FastAPI + SQLite backend in `backend/app`, React + Vite + Tailwind frontend in `frontend/src`, and agent prompt templates in `prompts/`. Start with `docs/ARCHITECTURE.md`.

## Rules
- Never fabricate capabilities, research results, metrics or test results. Report failures as failures.
- Never add automated outreach, logged-in automation of LinkedIn/Discord/X/Reddit, CAPTCHA bypass, or credential extraction.
- Never add a mandatory paid API or a heavy dependency (Redis, Postgres, Docker, LangChain, …) without an ADR in `docs/adr/`.
- Subprocesses: argv lists only, never `shell=True`.
- Agent output is untrusted. It enters only through `schemas.ResearchReport` validation and `ingest.ingest_report`.
- A model score never overrides the hard gates in `ingest.assess`. Nothing becomes VERIFIED automatically.
- Mock data must set `is_mock=1` and be labelled. It must never appear as real results.
- Do not commit `data/`, `workspace/runs/`, `.env*`, or any real prospect data.
- Do not commit or push without the owner's authorisation.

## Commands
```powershell
cd backend; ..\.venv\Scripts\python -m pytest -q        # backend tests
cd frontend; npm run build                               # type-check + build
powershell -ExecutionPolicy Bypass -File scripts\start.ps1   # run at http://127.0.0.1:8765
```

## When you change something
Update `docs/DEVELOPMENT_STATUS.md`, `CHANGELOG.md`, and `docs/KNOWN_LIMITATIONS.md` if behaviour or limits changed.
