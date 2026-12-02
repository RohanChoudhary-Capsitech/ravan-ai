# ADR 0002 — SQLite through stdlib `sqlite3`, no ORM
Status: accepted · 2026-12-02

Single user, local, about 8 tables, no migrations yet. `sqlite3` with WAL mode is enough. SQLAlchemy would add a dependency and a layer without solving a current problem.
Revisit when the first schema migration is needed: start with a `schema_version` table and plain SQL migration files.
~~Shortcut: FastAPI request threads share one connection.~~ **Revised 2026-12-02:** the shared connection broke once the Business dashboard fired parallel requests (interleaved reads produced corrupt rows and 500s). The API now uses `db.PerThread`, one connection per thread, with WAL mode for concurrent readers. A regression test covers parallel requests.
