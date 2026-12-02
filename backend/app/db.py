"""SQLite storage. stdlib sqlite3 is enough for a single-user local app (see docs/adr/0002)."""
import json
import os
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("RAVAN_DATA_DIR", ROOT / "data"))
DB_PATH = DATA_DIR / "ravan.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS profiles (
  id TEXT PRIMARY KEY,               -- 'personal' | 'agency'
  data TEXT NOT NULL,                -- JSON, see schemas.Profile
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
  id TEXT PRIMARY KEY,
  objective TEXT NOT NULL,
  engine TEXT NOT NULL,              -- client_hunter | lead_generator | opportunity_radar | verification
  provider TEXT NOT NULL,
  mode TEXT NOT NULL DEFAULT 'single',
  profile_scope TEXT NOT NULL DEFAULT 'combined',
  allowed_sources TEXT NOT NULL DEFAULT '[]',
  freshness_days INTEGER NOT NULL DEFAULT 60,
  timeout_s INTEGER NOT NULL DEFAULT 900,
  target_lead_id INTEGER,            -- for verification tasks
  status TEXT NOT NULL,              -- queued | running | succeeded | failed | cancelled | interrupted
  pid INTEGER,
  created_at TEXT NOT NULL,
  started_at TEXT,
  finished_at TEXT,
  failure_reason TEXT,
  run_dir TEXT,
  stats TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS task_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  task_id TEXT NOT NULL REFERENCES tasks(id),
  ts TEXT NOT NULL,
  level TEXT NOT NULL,
  message TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS leads (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  canonical_url TEXT NOT NULL UNIQUE,
  opportunity_type TEXT NOT NULL,    -- ACTIVE_REQUIREMENT | EMERGING_SIGNAL | ICP_PROSPECT
  title TEXT NOT NULL,
  company TEXT,
  buyer TEXT,
  industry TEXT,
  country TEXT,
  website TEXT,
  service TEXT,
  description TEXT,
  budget_text TEXT,
  budget_amount REAL,
  currency TEXT,
  source_platform TEXT,
  source_url TEXT NOT NULL,
  publication_date TEXT,
  deadline TEXT,
  buying_intent TEXT NOT NULL DEFAULT 'unknown',
  personal_fit TEXT NOT NULL DEFAULT 'unknown',
  agency_fit TEXT NOT NULL DEFAULT 'unknown',
  fulfillment TEXT NOT NULL DEFAULT 'NEEDS_REVIEW',
  verification_status TEXT NOT NULL DEFAULT 'UNVERIFIED',
  opportunity_state TEXT NOT NULL DEFAULT 'UNKNOWN',
  sales_stage TEXT NOT NULL DEFAULT 'DISCOVERED',
  qualification_reason TEXT,
  signal_explanation TEXT,
  alternative_explanations TEXT,
  contact_channels TEXT NOT NULL DEFAULT '[]',
  red_flags TEXT NOT NULL DEFAULT '[]',
  missing_info TEXT NOT NULL DEFAULT '[]',
  next_action TEXT,
  score INTEGER,
  score_breakdown TEXT NOT NULL DEFAULT '{}',
  score_override INTEGER,
  override_reason TEXT,
  first_task_id TEXT,
  agents TEXT NOT NULL DEFAULT '[]',
  last_verified TEXT,
  is_mock INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS evidence (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  lead_id INTEGER NOT NULL REFERENCES leads(id),
  task_id TEXT,
  provider TEXT,
  source_url TEXT NOT NULL,
  quote TEXT NOT NULL,
  paid_evidence TEXT,
  captured_at TEXT NOT NULL,
  UNIQUE(lead_id, source_url, quote)
);
CREATE TABLE IF NOT EXISTS duplicate_candidates (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  lead_id INTEGER NOT NULL REFERENCES leads(id),
  other_lead_id INTEGER NOT NULL REFERENCES leads(id),
  reason TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'open',  -- open | merged | dismissed
  UNIQUE(lead_id, other_lead_id)
);
CREATE TABLE IF NOT EXISTS rejections (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  task_id TEXT,
  source_url TEXT,
  reason TEXT NOT NULL,
  ts TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS lead_tasks (
  lead_id INTEGER NOT NULL REFERENCES leads(id),
  task_id TEXT NOT NULL,
  PRIMARY KEY (lead_id, task_id)
);
CREATE TABLE IF NOT EXISTS notes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  lead_id INTEGER NOT NULL REFERENCES leads(id),
  ts TEXT NOT NULL,
  text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL,
  entity TEXT NOT NULL,
  entity_id TEXT NOT NULL,
  action TEXT NOT NULL,
  detail TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS lead_aliases (  -- URL of a lead merged into another (merge.py)
  canonical_url TEXT PRIMARY KEY,
  lead_id INTEGER NOT NULL REFERENCES leads(id)
);
CREATE TABLE IF NOT EXISTS campaigns (  -- saved searches, optionally repeated (campaigns.py)
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  engine TEXT NOT NULL,
  objective TEXT NOT NULL,
  allowed_sources TEXT NOT NULL DEFAULT '[]',
  freshness_days INTEGER NOT NULL DEFAULT 60,
  every_days INTEGER NOT NULL DEFAULT 0,   -- 0 = only when the owner presses Run
  enabled INTEGER NOT NULL DEFAULT 1,
  last_run_at TEXT,
  created_at TEXT NOT NULL
);
"""

JSON_COLS = {"allowed_sources", "stats", "contact_channels", "red_flags", "missing_info",
             "score_breakdown", "agents", "data", "detail"}


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(path: Path | None = None) -> sqlite3.Connection:
    path = path or DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=10, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("PRAGMA journal_mode=WAL")
    return con


MIGRATIONS = [  # additive only; existing rows are kept
    ("tasks", "stage", "TEXT"),
    ("tasks", "batch_id", "TEXT"),
    ("leads", "follow_up_on", "TEXT"),
    ("leads", "outreach_draft", "TEXT"),
    ("tasks", "campaign_id", "INTEGER"),
    ("tasks", "playbook", "TEXT"),       # prompts/playbooks/<name>.md appended to the prompt
    ("campaigns", "playbook", "TEXT"),
    ("campaigns", "collection", "TEXT"),  # groups saved searches, e.g. "Mobile Gaming Clients"
    ("leads", "platform", "TEXT"),       # android | ios | both | other | unknown
    ("leads", "genre", "TEXT"),
    ("leads", "engine", "TEXT"),
    ("leads", "project_size", "TEXT"),   # small | medium | large | unknown
    ("leads", "second_check", "TEXT"),  # confirmed | disputed | inconclusive (verify.py)
    ("leads", "second_check_detail", "TEXT"),
    ("leads", "second_check_by", "TEXT"),
    ("leads", "second_check_at", "TEXT"),
    ("leads", "second_check_task", "TEXT"),
    ("evidence", "check_status", "TEXT"),  # match | partial | not_found | cannot_check (quotecheck.py)
    ("evidence", "check_detail", "TEXT"),
    ("evidence", "checked_at", "TEXT"),
]


class PerThread:
    """One SQLite connection per thread, used like a connection. Sharing a single connection across
    FastAPI's request threads let concurrent reads interleave (seen as a JSONDecodeError on the dashboard)."""

    def __init__(self, path: Path | None = None):
        self._path, self._local = path, threading.local()

    def _con(self) -> sqlite3.Connection:
        c = getattr(self._local, "con", None)
        if c is None:
            c = self._local.con = connect(self._path)
        return c

    def __getattr__(self, name):
        return getattr(self._con(), name)


def init(con: sqlite3.Connection) -> None:
    con.executescript(SCHEMA)
    con.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    for table, col, typ in MIGRATIONS:
        if col not in {r[1] for r in con.execute(f"PRAGMA table_info({table})")}:
            con.execute(f"ALTER TABLE {table} ADD COLUMN {col} {typ}")
    # backfill for leads stored before lead_tasks existed
    con.execute("INSERT OR IGNORE INTO lead_tasks(lead_id, task_id) SELECT lead_id, task_id FROM evidence "
                "WHERE task_id IS NOT NULL")
    con.commit()


def row(r: sqlite3.Row | None) -> dict | None:
    if r is None:
        return None
    d = dict(r)
    for k in JSON_COLS & d.keys():
        if isinstance(d[k], str):
            d[k] = json.loads(d[k])
    return d


def rows(rs) -> list[dict]:
    return [row(r) for r in rs]


def audit(con, entity: str, entity_id, action: str, detail: dict | None = None) -> None:
    con.execute("INSERT INTO audit(ts, entity, entity_id, action, detail) VALUES (?,?,?,?,?)",
                (now(), entity, str(entity_id), action, json.dumps(detail or {})))
