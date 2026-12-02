"""Backup / restore of the local database with SQLite's online backup API (safe while the app runs).

Backups live in data/backups/ as ravan-YYYYMMDD-HHMMSS.db plus a .json manifest (what was in it).
The newest KEEP backups are kept. A backup is made automatically once a day at startup and always
right before a restore, so a restore can itself be undone.
"""
import json
import re
import sqlite3
import time
from datetime import datetime, timedelta, timezone

from . import db

KEEP = 10
NAME = re.compile(r"^ravan-\d{8}-\d{6}(-\d+)?\.db$")
COUNTED = ("leads", "evidence", "notes", "tasks", "profiles")


def folder():
    return db.DATA_DIR / "backups"  # read at call time so tests with their own data dir work


def _counts(con) -> dict:
    return {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in COUNTED}


def create(reason: str = "manual", protect: str | None = None) -> dict:
    d = folder()
    d.mkdir(parents=True, exist_ok=True)
    stem = "ravan-" + time.strftime("%Y%m%d-%H%M%S")
    path, n = d / f"{stem}.db", 1
    while path.exists():  # two backups in the same second
        path, n = d / f"{stem}-{n}.db", n + 1
    src, dst = db.connect(), sqlite3.connect(path)
    try:
        src.backup(dst)
        info = {"name": path.name, "created_at": db.now(), "reason": reason, "counts": _counts(dst)}
    finally:
        dst.close()
        src.close()
    info["size_bytes"] = path.stat().st_size
    path.with_suffix(".json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    _prune(protect)
    return info


def _files():
    return sorted(folder().glob("ravan-*.db"), key=lambda p: p.stat().st_mtime_ns)  # oldest first


def _prune(protect: str | None = None):
    for old in _files()[:-KEEP]:
        if old.name == protect:  # the backup being restored must survive its own safety backup
            continue
        old.unlink()
        old.with_suffix(".json").unlink(missing_ok=True)


def list_all() -> list[dict]:
    out = []
    for p in reversed(_files()):
        try:
            info = json.loads(p.with_suffix(".json").read_text(encoding="utf-8"))
        except (OSError, ValueError):  # manifest missing: still list it, it can be restored
            info = {"name": p.name, "created_at": None, "reason": "unknown", "counts": None}
        info["size_bytes"] = p.stat().st_size
        out.append(info)
    return out


def auto_daily():
    """At startup: back up if the newest backup is older than a day (or none exists)."""
    latest = next((b for b in list_all() if b.get("created_at")), None)
    if latest and datetime.fromisoformat(latest["created_at"]) > datetime.now(timezone.utc) - timedelta(days=1):
        return None
    if not db.DB_PATH.exists():
        return None
    return create("daily automatic")


class RestoreError(Exception):
    pass


def restore(name: str, con) -> dict:
    if not NAME.match(name):  # also blocks path traversal; only our own file names are accepted
        raise RestoreError("unknown backup")
    path = folder() / name
    if not path.exists():
        raise RestoreError("unknown backup")
    if con.execute("SELECT 1 FROM tasks WHERE status IN ('queued','running')").fetchone():
        raise RestoreError("a search is running; wait for it to finish or stop it first")
    src = sqlite3.connect(path)
    try:
        if src.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RestoreError("this backup file is damaged")
        safety = create("before restore", protect=name)  # so the restore can be undone
        live = db.connect()
        try:
            src.backup(live)
            db.init(live)  # an older backup may predate newer columns
            live.commit()
            db.audit(live, "backup", name, "restored", {"safety_backup": safety["name"]})
            live.commit()
        finally:
            live.close()
    finally:
        src.close()
    return {"restored": name, "safety_backup": safety["name"]}
