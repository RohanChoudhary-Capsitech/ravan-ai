"""Second-AI verification (B-03): a different agent re-checks one lead from scratch.

Its report (same ravan.report.v1 schema) is turned into a verdict on the lead:
  confirmed    - the second AI found it genuine and open, with its own quote
  disputed     - the second AI rejected it (reason stored)
  inconclusive - it could not reach the source or decide
The verdict is shown next to the owner's own check. It never sets VERIFIED (that stays the owner's call)
and never changes "Found by", because the verifier did not find the lead.
"""
import json

from . import db
from .ingest import canonical_url
from .schemas import ResearchReport

LEAD_FIELDS = ("opportunity_type", "title", "company", "buyer", "service", "description", "source_url",
               "publication_date", "deadline", "budget_text")


def lead_brief(con, lead_id: int) -> str:
    lead = db.row(con.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone())
    ev = con.execute("SELECT quote, paid_evidence FROM evidence WHERE lead_id=? ORDER BY id LIMIT 1", (lead_id,)).fetchone()
    facts = {k: lead[k] for k in LEAD_FIELDS}
    facts["claimed_quote"] = ev["quote"] if ev else None
    facts["claimed_paid_evidence"] = ev["paid_evidence"] if ev else None
    return "```json\n" + json.dumps(facts, indent=2, ensure_ascii=False) + "\n```"


def pick_verifier(lead_agents: list[str], team: list[str], requested: str | None = None) -> str | None:
    """A researcher that did NOT find the lead; None if every available one did."""
    if requested:
        return requested if requested in team and requested not in lead_agents else None
    return next((p for p in team if p not in lead_agents), None)


def verdict(lead: dict, report: ResearchReport) -> tuple[str, str]:
    url = canonical_url(lead["source_url"])
    same = [o for o in report.opportunities if canonical_url(o.source_url) == url]
    opp = same[0] if same else (report.opportunities[0] if len(report.opportunities) == 1 else None)
    rej = next((r for r in report.rejected if r.source_url and canonical_url(r.source_url) == url), None) \
        or (report.rejected[0] if len(report.rejected) == 1 and not report.opportunities else None)
    if opp and opp.evidence_quote.strip():
        detail = f'"{opp.evidence_quote.strip()[:400]}"'
        if not same:
            detail += f" (confirmed on {opp.source_url})"
        if opp.deadline and lead.get("deadline") and opp.deadline != lead["deadline"]:
            detail += f". Note: it gives the deadline as {opp.deadline}, not {lead['deadline']}"
        return "confirmed", detail
    if rej:
        return "disputed", rej.reason or "rejected without a stated reason"
    why = (report.access_limitations or [report.notes or "it could not decide"])[0]
    return "inconclusive", str(why)[:500]


def apply(con, task: dict, report: ResearchReport) -> dict:
    lead = db.row(con.execute("SELECT * FROM leads WHERE id=?", (task["target_lead_id"],)).fetchone())
    if not lead:
        return {"verdict": "inconclusive", "detail": "the lead no longer exists"}
    status, detail = verdict(lead, report)
    con.execute("UPDATE leads SET second_check=?, second_check_detail=?, second_check_by=?, second_check_at=?, "
                "second_check_task=? WHERE id=?", (status, detail, task["provider"], db.now(), task["id"], lead["id"]))
    db.audit(con, "lead", lead["id"], f"second AI check: {status}", {"by": task["provider"], "detail": detail})
    con.commit()
    return {"verdict": status, "detail": detail}
