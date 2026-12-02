"""Business-facing views over stored records: priority, disclosed budgets, recommended actions,
the management report and outreach drafts. Everything here is derived from rows in the database;
nothing is estimated or invented.
"""
import json
import re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone

from . import db
from .schemas import Profile

OPEN_STAGES = ("DISCOVERED", "SHORTLISTED")
IN_PROGRESS = ("CONTACTED", "REPLIED", "MEETING", "NEGOTIATION")
INTERESTED = ("REPLIED", "MEETING", "NEGOTIATION")


def priority(lead: dict) -> str:
    """high | medium | low | closed. Hard gates always mean low, whatever the score."""
    if (lead["verification_status"] == "REJECTED" or lead["sales_stage"] in ("ARCHIVED", "LOST", "WON")
            or lead["opportunity_state"] in ("EXPIRED", "CLOSED")):
        return "closed"
    if (lead.get("score_breakdown") or {}).get("gates") and lead.get("score_override") is None:
        return "low"
    s = lead["score_override"] if lead.get("score_override") is not None else (lead["score"] or 0)
    return "high" if s >= 60 else "medium" if s >= 40 else "low"


CUR = {"$": "USD", "€": "EUR", "£": "GBP", "₹": "INR", "¥": "JPY"}
_AMOUNT = re.compile(
    r"(?P<pre>[$€£₹¥]|\b(?:USD|EUR|GBP|INR|MYR|SEK|NOK|DKK|CAD|AUD|CHF|SGD|AED|JPY)\b)?\s*"
    r"(?P<num>\d{1,3}(?:[,.\s]\d{3})+|\d+(?:\.\d+)?)\s*(?P<mult>k|m|million|thousand)?\b\s*"
    r"(?P<post>\b(?:USD|EUR|GBP|INR|MYR|SEK|NOK|DKK|CAD|AUD|CHF|SGD|AED|JPY)\b)?", re.I)


def parse_budget(text: str | None) -> tuple[float, str] | None:
    """First explicit amount with a currency, or None. For a range this is the lower bound, which is conservative.
    shortcut: regex covers common '$5k', 'EUR 120,000', 'MYR 5600' forms; anything else is 'not disclosed'."""
    if not text:
        return None
    for m in _AMOUNT.finditer(text):
        cur = m.group("pre") or m.group("post")
        if not cur:
            continue
        raw = m.group("num")  # "1,000" / "1.000" / "1 000" are thousands; "1.5" is a decimal
        num = float(re.sub(r"[,.\s]", "", raw) if re.fullmatch(r"\d{1,3}(?:[,.\s]\d{3})+", raw) else raw)
        mult = (m.group("mult") or "").lower()
        num *= 1_000 if mult in ("k", "thousand") else 1_000_000 if mult in ("m", "million") else 1
        return num, CUR.get(cur, cur.upper())
    return None


def known_value(leads: list[dict]) -> dict:
    """Sum of disclosed budgets of open active requirements, per currency. Unknown budgets are counted, not guessed."""
    totals, with_budget, unknown = defaultdict(float), 0, 0
    for l in leads:
        if l["opportunity_type"] != "ACTIVE_REQUIREMENT" or priority(l) == "closed":
            continue
        b = parse_budget(l["budget_text"])
        if b:
            totals[b[1]] += b[0]
            with_budget += 1
        else:
            unknown += 1
    return {"by_currency": dict(totals), "with_budget": with_budget, "budget_unknown": unknown}


def _days_until(d: str | None) -> int | None:
    m = re.match(r"\d{4}-\d{2}-\d{2}", d or "")
    return (date.fromisoformat(m.group()) - date.today()).days if m else None


def actions(con, limit: int = 5) -> list[dict]:
    leads = db.rows(con.execute("SELECT * FROM leads WHERE is_mock=0"))
    for l in leads:
        l["priority"] = priority(l)
    live = [l for l in leads if l["priority"] != "closed"]
    rank = {"high": 0, "medium": 1, "low": 2}
    out = []

    def add(kind, l, title, why):
        out.append({"kind": kind, "lead_id": l["id"], "title": title, "company": l["company"] or l["buyer"],
                    "why": why, "priority": l["priority"]})

    # 21 days: tender responses need preparation time
    soon = sorted((l for l in live if (d := _days_until(l["deadline"])) is not None and 0 <= d <= 21),
                  key=lambda l: l["deadline"])
    for l in soon[:limit]:
        d = _days_until(l["deadline"])
        add("deadline", l, l["title"], f"Applications close {'today' if d == 0 else f'in {d} day' + ('s' if d > 1 else '')}"
                                       f" ({l['deadline']}). Decide now whether to respond.")
    seen = {a["lead_id"] for a in out}
    contact = sorted((l for l in live if l["opportunity_type"] == "ACTIVE_REQUIREMENT" and l["sales_stage"] in OPEN_STAGES
                      and l["priority"] in ("high", "medium") and l["id"] not in seen),
                     key=lambda l: (rank[l["priority"]], -(l["score"] or 0)))
    for l in contact[:limit]:
        add("contact", l, l["title"], l["qualification_reason"] or "They are publicly asking for a service you offer.")
    today = date.today().isoformat()
    for l in [l for l in live if l["follow_up_on"] and l["follow_up_on"] <= today and l["sales_stage"] in IN_PROGRESS][:limit]:
        add("follow_up", l, l["title"], f"You planned to follow up on {l['follow_up_on']}.")
    week_ago = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    again = {r[0] for r in con.execute("SELECT DISTINCT entity_id FROM audit WHERE entity='lead' AND action='seen_again' "
                                       "AND ts>=?", (week_ago,))}
    for l in [l for l in live if str(l["id"]) in again and l["created_at"] < week_ago][:limit]:
        add("update", l, l["title"], "Found again by a recent search; there may be new information.")
    research = sorted((l for l in live if l["opportunity_type"] in ("ICP_PROSPECT", "EMERGING_SIGNAL")
                       and l["sales_stage"] == "DISCOVERED" and l["priority"] in ("high", "medium")),
                      key=lambda l: -(l["score"] or 0))
    for l in research[:limit]:
        add("research", l, l["title"], l["signal_explanation"] or l["qualification_reason"]
            or "Matches your ideal client; no request yet.")
    return out


def report(con, days: int = 7) -> dict:
    leads = db.rows(con.execute("SELECT * FROM leads WHERE is_mock=0"))
    for l in leads:
        l["priority"] = priority(l)
    now = datetime.now(timezone.utc)
    today = now.date().isoformat()
    since = (now - timedelta(days=days)).isoformat()
    src = Counter((l["source_platform"] or "Unknown").strip() for l in leads)
    tasks = db.rows(con.execute("SELECT provider, status, stats FROM tasks WHERE engine != 'import'"))
    runs = Counter((t["provider"], t["status"]) for t in tasks)
    claude_equiv = sum((t["stats"].get("usage") or {}).get("total_cost_usd") or 0 for t in tasks if t["provider"] == "claude")
    return {
        "generated_at": now.isoformat(timespec="seconds"),
        "period_days": days,
        "new_today": sum(l["created_at"][:10] == today for l in leads),
        "new_in_period": sum(l["created_at"] >= since for l in leads),
        "active_requirements": sum(l["opportunity_type"] == "ACTIVE_REQUIREMENT" for l in leads),
        # scoped to active requirements: the report shows these as a breakdown of that tile
        "verified_by_owner": sum(l["verification_status"] == "VERIFIED" for l in leads
                                 if l["opportunity_type"] == "ACTIVE_REQUIREMENT"),
        "evidence_backed": sum(l["verification_status"] == "PARTIALLY_VERIFIED" for l in leads
                               if l["opportunity_type"] == "ACTIVE_REQUIREMENT"),
        "potential_customers": sum(l["opportunity_type"] == "ICP_PROSPECT" for l in leads),
        "future_opportunities": sum(l["opportunity_type"] == "EMERGING_SIGNAL" for l in leads),
        "by_source": src.most_common(),
        "by_stage": Counter(l["sales_stage"] for l in leads),
        "won": sum(l["sales_stage"] == "WON" for l in leads),
        "known_value": known_value(leads),
        "budgets": [{"lead_id": l["id"], "title": l["title"], "company": l["company"], "budget": l["budget_text"]}
                    for l in leads if parse_budget(l["budget_text"]) and l["priority"] != "closed"],
        "searches": {"succeeded": sum(v for (p, s), v in runs.items() if s == "succeeded"),
                     "failed": sum(v for (p, s), v in runs.items() if s in ("failed", "interrupted")),
                     "by_agent": {p: sum(v for (q, s), v in runs.items() if q == p) for p, _ in runs}},
        "expenses": {"additional_spend": 0,
                     "note": "Searches run on existing Claude and ChatGPT subscriptions; no paid API is used.",
                     "claude_api_equivalent_usd": round(claude_equiv, 2)},
    }


def draft(con, lead: dict) -> str:
    """Template outreach draft from stored facts only. Unknown facts become [placeholders] for the owner to fill."""
    mode = setting(con, "work_mode", "both")
    pid = "agency" if lead["fulfillment"] == "AGENCY" or mode == "agency" else "personal"
    r = db.row(con.execute("SELECT data FROM profiles WHERE id=?", (pid,)).fetchone())
    p = Profile(**(r["data"] if r else {}))
    who = p.display_name or "[your name / studio]"
    need = (lead["service"] or lead["title"]).strip().rstrip(".")
    match = [s for s in p.services if any(w in (lead["service"] or lead["title"]).lower()
                                          for w in re.findall(r"[a-z]{4,}", s.lower()))]
    offer = ", ".join(match[:3]) or (", ".join(p.services[:3]) if p.services else "[the relevant service you offer]")
    tech = ", ".join(p.technologies[:4]) or "[your main technologies]"
    portfolio = p.portfolio[0] if p.portfolio else "[link to a relevant project]"
    greet = f"Hi {lead['buyer']}," if lead["buyer"] and lead["buyer"] != lead["company"] else "Hello,"
    if lead["opportunity_type"] == "ACTIVE_REQUIREMENT":
        opener = f"I saw your request for {need[0].lower() + need[1:]} on {lead['source_platform'] or 'your listing'}."
        ask = "Is this still open? If so, I'd be glad to share a short plan and an estimate."
    elif lead["opportunity_type"] == "EMERGING_SIGNAL":
        opener = f"Congratulations on the recent news: {lead['title']}."
        ask = "If you're planning extra capacity for this, would a short call to see whether we can help be useful?"
    else:
        opener = f"I've been following {lead['company'] or 'your company'}'s work and think {offer.lower()} could support it."
        ask = "Would you be open to a short conversation?"
    # game facts from the source, never guessed: "...a Unity puzzle game for Android and iOS."
    plat = {"android": "Android", "ios": "iOS", "both": "Android and iOS"}.get(lead.get("platform") or "")
    game = " ".join(x for x in (lead.get("engine"), lead.get("genre")) if x)
    if game or plat:
        known = [t.lower() for t in p.technologies]
        uses = (f" We already build with {lead['engine']}." if lead.get("engine") and lead["engine"].lower() in known
                else "")
        opener += f" It sounds like a {game + ' ' if game else ''}game{' for ' + plat if plat else ''}.{uses}"
    return (f"{greet}\n\n{opener}\n\nI'm {who}. We work on {offer} using {tech}. A relevant example: {portfolio}.\n\n"
            f"{ask}\n\nBest regards,\n{who}")


def setting(con, key: str, default=None):
    r = con.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return json.loads(r[0]) if r else default
