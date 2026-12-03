"""AI usage dashboard: how much each AI researcher worked, and when it hit its plan's usage limit.

Built only from RAVAN's own task records. RAVAN can't see how much of a plan is left (that lives in the
provider's own app); it only knows its own searches and the limit messages they ended with.
"""
import json
import re
from datetime import datetime, timedelta, timezone

LIMIT = re.compile(r"hit your .{0,20}limit|usage limit|rate limit|quota", re.I)
RESETS = re.compile(r"resets? (?:at )?([^.;\n]{3,40})", re.I)
LIMIT_WINDOW = timedelta(hours=5)  # Claude and Codex plans count usage in 5-hour windows


def _local(iso: str) -> datetime:
    return datetime.fromisoformat(iso).astimezone()


def summary(con, days: int = 7, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    since = (now - timedelta(days=days)).isoformat() if days else ""
    rows = con.execute("SELECT provider, status, created_at, stats, failure_reason FROM tasks WHERE engine != 'import' "
                       "AND provider NOT IN ('manual', 'you') AND created_at >= ? ORDER BY created_at", (since,)).fetchall()
    agents: dict[str, dict] = {}
    for provider, status, created, stats, reason in rows:
        a = agents.setdefault(provider, {
            "provider": provider, "searches": 0, "succeeded": 0, "limit_stopped": 0, "other_failed": 0,
            "minutes": 0.0, "finished_minutes": 0.0, "turns": 0, "api_equivalent_usd": 0.0, "tokens_in": 0, "tokens_out": 0,
            "last_success_at": None, "last_limit_at": None, "last_limit_message": None, "daily": {}})
        st = json.loads(stats or "{}")
        usage = st.get("usage") or {}
        a["searches"] += 1
        a["minutes"] += (st.get("duration_s") or 0) / 60
        a["turns"] += usage.get("num_turns") or 0
        a["api_equivalent_usd"] += usage.get("total_cost_usd") or 0  # Claude only: what the API would have charged
        a["tokens_in"] += usage.get("input_tokens") or 0
        a["tokens_out"] += usage.get("output_tokens") or 0
        day = a["daily"].setdefault(_local(created).date().isoformat(), {"succeeded": 0, "limit_stopped": 0, "other_failed": 0})
        if status == "succeeded":
            kind = "succeeded"
            a["last_success_at"] = created
            a["finished_minutes"] += (st.get("duration_s") or 0) / 60
        elif status in ("failed", "interrupted") and reason and LIMIT.search(reason):
            kind = "limit_stopped"
            a["last_limit_at"] = created
            m = RESETS.search(reason)
            a["last_limit_message"] = ("resets " + m.group(1).strip()) if m else reason[:120]
        elif status in ("failed", "interrupted", "cancelled"):
            kind = "other_failed"
        else:
            continue  # queued or running: not finished yet
        a[kind] += 1
        day[kind] += 1
    out = []
    for a in agents.values():
        a["minutes"] = round(a["minutes"], 1)
        # a search stopped by the limit fails in seconds, so it would make the average look misleadingly short
        a["avg_finished_minutes"] = round(a.pop("finished_minutes") / a["succeeded"], 1) if a["succeeded"] else None
        a["api_equivalent_usd"] = round(a["api_equivalent_usd"], 2)
        # probably still limited: the last limit stop is recent and nothing succeeded after it
        last = a["last_limit_at"]
        a["probably_limited_now"] = bool(last and now - datetime.fromisoformat(last) < LIMIT_WINDOW
                                         and (a["last_success_at"] or "") < last)
        a["daily"] = [{"day": d, **v} for d, v in sorted(a["daily"].items())]
        out.append(a)
    out.sort(key=lambda a: -a["searches"])
    return {"days": days, "agents": out}
