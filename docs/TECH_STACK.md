# Tech stack
| Layer | Choice | Notes |
|---|---|---|
| Backend | Python 3.14 (3.12+ supported), FastAPI, Pydantic v2, Uvicorn, pypdf | REST + SSE; pypdf reads PDFs for the quote checker |
| Storage | SQLite via stdlib `sqlite3`, WAL | ADR 0002 |
| Agent execution | `subprocess.Popen` per task in a worker thread | ADR 0003 |
| Agent contract | JSON Schema `ravan.report.v1` + Pydantic validation | `schemas.py` |
| Frontend | React 19, TypeScript, Vite 8, Tailwind CSS v4, lucide-react | ADR 0005: no shadcn yet |
| Tests | pytest (backend), `tsc -b` + Vite build (frontend) | Vitest/Playwright: B-11 |
| Run | `scripts/start.ps1`, a single process on 127.0.0.1:8765 | |

Deliberately not used: Redis, PostgreSQL, Docker, queues, vector DBs, LangChain, CrewAI, any paid API. None solves a current problem.
