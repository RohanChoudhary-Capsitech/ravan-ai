"""Saved searches ("campaigns") and the in-app scheduler that repeats them.

The scheduler is a thread inside the RAVAN server, so repeated searches run only while RAVAN is open.
A search that came due while RAVAN was closed runs once shortly after it starts again (never several
times to catch up). A campaign never starts again while its previous run is still going.
"""
import threading
from datetime import datetime, timedelta, timezone

from . import db

CHECK_EVERY_S = 300
FIRST_CHECK_AFTER_S = 60  # give the owner a minute after opening RAVAN before searches start


def next_run(c: dict) -> str | None:
    if not c["enabled"] or not c["every_days"]:
        return None
    if not c["last_run_at"]:
        return db.now()
    return (datetime.fromisoformat(c["last_run_at"]) + timedelta(days=c["every_days"])).isoformat(timespec="seconds")


def running(con, cid: int) -> bool:
    return con.execute("SELECT 1 FROM tasks WHERE campaign_id=? AND status IN ('queued','running')",
                       (cid,)).fetchone() is not None


def list_all(con) -> list[dict]:
    out = []
    for c in db.rows(con.execute("SELECT * FROM campaigns ORDER BY id DESC")):
        c["enabled"] = bool(c["enabled"])
        c["next_run_at"] = next_run(c)
        c["running"] = running(con, c["id"])
        last = con.execute("SELECT batch_id FROM tasks WHERE campaign_id=? ORDER BY created_at DESC LIMIT 1",
                           (c["id"],)).fetchone()
        c["last_search_id"] = last[0] if last else None
        out.append(c)
    return out


def due(con, now: datetime | None = None) -> list[dict]:
    now = now or datetime.now(timezone.utc)
    return [c for c in list_all(con)
            if c["next_run_at"] and datetime.fromisoformat(c["next_run_at"]) <= now and not c["running"]]


def run(con, c: dict, start_search) -> dict:
    """start_search(con, objective, engine, allowed_sources, freshness_days, campaign_id) -> search dict."""
    res = start_search(con, c["objective"], c["engine"], c["allowed_sources"], c["freshness_days"], c["id"])
    con.execute("UPDATE campaigns SET last_run_at=? WHERE id=?", (db.now(), c["id"]))
    db.audit(con, "campaign", c["id"], "run", {"batch_id": res["batch_id"]})
    con.commit()
    return res


def run_due(con, start_search) -> list[str]:
    started = []
    for c in due(con):
        try:
            started.append(run(con, c, start_search)["batch_id"])
        except Exception as e:  # e.g. no agent installed: record it and try again next time it is due
            db.audit(con, "campaign", c["id"], "run_failed", {"error": str(e)[:300]})
            con.commit()
    return started


def start_scheduler(con, start_search) -> threading.Event:
    stop = threading.Event()

    def loop():
        if stop.wait(FIRST_CHECK_AFTER_S):
            return
        while True:
            try:
                run_due(con, start_search)
            except Exception as e:  # the scheduler must survive anything one check throws
                print(f"scheduler check failed: {e}")
            if stop.wait(CHECK_EVERY_S):
                return

    threading.Thread(target=loop, daemon=True, name="campaign-scheduler").start()
    return stop
