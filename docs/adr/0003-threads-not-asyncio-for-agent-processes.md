# ADR 0003 — Worker thread + `subprocess.Popen` per task
Status: accepted · 2026-12-02

Asyncio subprocesses on Windows need the Proactor event loop, and uvicorn reload or some configurations switch the loop type. A daemon thread per task that polls `Popen` once a second is simple, works on Windows and POSIX, and supports timeout and cancellation (`taskkill /T /F` kills the CLI's child processes too).
Task state is persisted in SQLite. On startup, tasks left `queued` or `running` are marked `interrupted` and are never shown as running. Live progress reaches the UI through SSE built from the stored `task_events` rows.
No queue system (Redis or Celery): there is one user and a handful of concurrent tasks.
