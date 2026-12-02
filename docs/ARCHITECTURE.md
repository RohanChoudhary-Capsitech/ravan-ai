# Architecture

```
 Browser (React SPA, served by FastAPI) --REST + SSE-->  FastAPI on 127.0.0.1:8765
                                                             |
   runner.py (1 worker thread per task)                     ingest.py
     build prompt <- prompts/<engine>.md + profiles           validate (schemas.py)
     Popen(argv list, cwd=workspace/runs/<task>)              canonical URL -> exact dedupe
     timeout / cancel (taskkill /T) / heartbeat               company match -> duplicate candidate
     parse -> ResearchReport (Pydantic) ------------------>   deterministic score + hard gates
                |                                                   |
   providers.py (ResearchProvider)                          db.py (sqlite3, WAL) -> data/ravan.db
   claude -p | codex exec | agy -p | manual import
```

## Modules (`backend/app`)
| File | Responsibility |
|---|---|
| `providers.py` | One class per agent CLI: discovery, auth check, capabilities, argv build, output parsing. No shell, ever. |
| `runner.py` | Task lifecycle (`queued -> running -> succeeded/failed/cancelled/interrupted`), events, prompt build, manual import. |
| `schemas.py` | `ravan.report.v1` JSON Schema handed to the agents, plus the Pydantic models that validate it and the API bodies. |
| `ingest.py` | Normalisation, dedup, deterministic qualification, storage, and the legacy Global Lead Report Standard v1.0 adapter. |
| `db.py` | Schema and helpers. |
| `main.py` | REST API, SSE stream, static frontend. |

## Engines
Client Hunter, Lead Generator and Opportunity Radar share one pipeline. They differ in prompt template (`prompts/*.md`), in the opportunity type requested, and in the scoring weights (`ingest.assess`). Separate engine packages were not created because no engine-specific code exists yet.

## Guarantees
- A task row exists before any process starts. Every state change writes an event and an audit row.
- A task is shown as `running` only while this server process holds a live `Popen` for it. After a restart it becomes `interrupted`.
- Raw agent I/O is kept in `workspace/runs/<task>/` (`prompt.md`, `stdout.txt`, `stderr.txt`, `report.json`, `schema.json`).
- Nothing from the database is sent to an agent except the owner's profile facts embedded in the prompt, and, for a second check, that one lead's public details (title, company, source URL, dates, budget and the claimed quote). Notes, sales stage and other leads are never sent.

## Execution modes
| Mode | Status |
|---|---|
| Single agent | Implemented |
| Parallel discovery | Team search: every ready researcher runs the same search (`POST /api/searches`). |
| Independent verification | Implemented: a researcher that did not find the lead re-checks it (`verify.py`) |
| Benchmark | Done manually in Phase 0 (`workspace/benchmark/`); in-app mode is B-04 |
| Scheduled | Implemented in-app: repeating searches while RAVAN is open (`campaigns.py`) |

Decisions: see `docs/adr/`.
