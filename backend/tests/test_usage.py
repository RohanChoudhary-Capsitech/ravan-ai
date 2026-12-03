import json
from datetime import datetime, timedelta, timezone

from app import db, usage

NOW = datetime(2026, 12, 3, 8, 0, tzinfo=timezone.utc)


def _db(tmp_path):
    con = db.connect(tmp_path / "u.db")
    db.init(con)
    return con


def _task(con, tid, provider, status, hours_ago, stats=None, reason=None, engine="client_hunter"):
    con.execute("INSERT INTO tasks(id, objective, engine, provider, status, created_at, stats, failure_reason) "
                "VALUES (?,?,?,?,?,?,?,?)", (tid, "x", engine, provider, status,
                                             (NOW - timedelta(hours=hours_ago)).isoformat(), json.dumps(stats or {}), reason))


def test_counts_time_cost_and_limit_stops(tmp_path):
    con = _db(tmp_path)
    _task(con, "a", "claude", "succeeded", 3,
          {"duration_s": 120, "usage": {"num_turns": 24, "total_cost_usd": 3.33}})
    _task(con, "b", "claude", "failed", 1, reason="exit 1; You've hit your 5-hour limit · resets 4:10pm (Asia/Kolkata)")
    _task(con, "c", "codex", "succeeded", 2, {"duration_s": 60, "usage": {"input_tokens": 1000, "output_tokens": 50}})
    _task(con, "d", "codex", "failed", 2, reason="internal error: OperationalError: database is locked")
    _task(con, "e", "manual", "succeeded", 1, engine="import")      # imports aren't AI work
    _task(con, "f", "codex", "succeeded", 24 * 10)                   # outside the 7-day window
    _task(con, "g", "codex", "running", 0)                           # not finished: not counted as an outcome
    con.commit()
    agents = {a["provider"]: a for a in usage.summary(con, 7, NOW)["agents"]}
    assert set(agents) == {"claude", "codex"}
    c = agents["claude"]
    assert (c["searches"], c["succeeded"], c["limit_stopped"], c["other_failed"]) == (2, 1, 1, 0)
    assert c["minutes"] == 2.0 and c["avg_finished_minutes"] == 2.0 and c["turns"] == 24 and c["api_equivalent_usd"] == 3.33
    assert c["last_limit_message"] == "resets 4:10pm (Asia/Kolkata)"
    assert c["probably_limited_now"] is True
    x = agents["codex"]
    assert (x["searches"], x["succeeded"], x["limit_stopped"], x["other_failed"]) == (3, 1, 0, 1)
    assert x["tokens_in"] == 1000 and x["probably_limited_now"] is False
    assert sum(d["succeeded"] + d["limit_stopped"] + d["other_failed"] for d in c["daily"]) == 2
    assert len(usage.summary(con, 0, NOW)["agents"][1]["daily"]) >= 1  # days=0: all time, includes the old one


def test_limit_clears_after_a_later_success_or_five_hours(tmp_path):
    con = _db(tmp_path)
    _task(con, "a", "claude", "failed", 6, reason="You've hit your 5-hour limit")
    con.commit()
    assert usage.summary(con, 7, NOW)["agents"][0]["probably_limited_now"] is False  # more than 5 hours ago
    _task(con, "b", "claude", "failed", 2, reason="You've hit your 5-hour limit")
    _task(con, "c", "claude", "succeeded", 1)
    con.commit()
    assert usage.summary(con, 7, NOW)["agents"][0]["probably_limited_now"] is False  # a search worked since
