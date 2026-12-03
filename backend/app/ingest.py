"""Validation -> normalisation -> dedup -> deterministic scoring -> storage.

Agents supply judgement (intent, fit). Python supplies objective facts (freshness,
expiry, evidence presence) and hard gates that a model score can never override.
"""
import json
import re
from datetime import date
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from . import db
from .schemas import Opportunity, ResearchReport

TRACKING = re.compile(r"^(utm_|fbclid|gclid|mc_|ref$|ref_src|igshid|si$|trk)", re.I)
UNPAID = re.compile(r"\b(unpaid|rev[- ]?share|revenue share|volunteer|no budget|for exposure)\b", re.I)
FRAUD = re.compile(r"\b(scam|fraud|pay (a|an) (fee|deposit) to apply|crypto wallet|telegram only)\b", re.I)
LEVEL_PTS = {"high": 1.0, "medium": 0.6, "low": 0.25, "none": 0.0, "unknown": 0.3}


def canonical_url(url: str) -> str:
    url = url.strip()
    if url.startswith("bsky:"):  # already canonical
        return url
    m = re.match(r"^at://([^/]+)/app\.bsky\.feed\.post/([^/?#]+)", url)
    if m:  # Bluesky AT-URI and web URL must dedupe to the same key
        return f"bsky:{m.group(1)}/{m.group(2)}"
    m = re.match(r"^https?://bsky\.app/profile/([^/]+)/post/([^/?#]+)", url, re.I)
    if m:
        return f"bsky:{m.group(1).lower()}/{m.group(2)}"
    p = urlsplit(url if "://" in url else "https://" + url)
    host = (p.hostname or "").lower().removeprefix("www.").removeprefix("m.").removeprefix("old.")
    if p.port and p.port not in (80, 443):
        host += f":{p.port}"
    q = sorted((k, v) for k, v in parse_qsl(p.query, keep_blank_values=False) if not TRACKING.match(k))
    path = re.sub(r"/+$", "", p.path) or "/"
    # Discourse topic slugs are cosmetic: /t/some-title/1724062 == /t/1724062
    path = re.sub(r"^/t/[^/]+/(\d+)", r"/t/\1", path)
    return urlunsplit(("https", host, path, urlencode(q), ""))


def on_sites(url: str, sites: list[str]) -> bool:
    """Is url on one of the owner's websites? 'reddit.com/r/x' matches old.reddit.com/r/x/comments/..., not reddit.com/r/xy."""
    p = urlsplit(url.strip())
    host, path = (p.hostname or "").lower().removeprefix("www."), p.path.rstrip("/").lower()
    for s in sites:
        h, _, sp = s.lower().partition("/")
        if (host == h or host.endswith("." + h)) and (not sp or path == "/" + sp or path.startswith("/" + sp + "/")):
            return True
    return False


def norm_company(name: str | None) -> str:
    if not name:
        return ""
    n = re.sub(r"\(.*?\)", "", name.lower())
    n = re.sub(r"\b(inc|ltd|llc|gmbh|studios?|games|co|limited|the)\b|[^a-z0-9]", "", n)
    return n


def parse_date(s: str | None) -> date | None:
    if not s:
        return None
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s)
    if not m:
        return None
    try:
        return date(*map(int, m.groups()))
    except ValueError:
        return None


def freshness_points(pub: date | None, today: date, window_days: int) -> float:
    """1.0 for today, linear to 0 at the freshness window. Unknown date = 0.2 (not 0, not trusted)."""
    if pub is None:
        return 0.2
    age = (today - pub).days
    if age < 0:
        return 0.5  # future-dated: suspicious, don't reward
    return max(0.0, 1 - age / max(window_days, 1))


def assess(o: Opportunity, today: date, window_days: int = 60) -> dict:
    """Deterministic qualification. Returns fields to store."""
    text = " ".join(filter(None, [o.title, o.description, o.evidence_quote, o.paid_evidence or ""]))
    flags = list(o.red_flags)
    pub, dl = parse_date(o.publication_date), parse_date(o.deadline)
    state = "UNKNOWN"
    gates = []
    if dl and dl < today:
        state = "EXPIRED"
        gates.append("deadline passed")
    has_evidence = bool(o.evidence_quote.strip()) and o.source_url.startswith(("http", "at://"))
    if not has_evidence:
        gates.append("no supporting evidence")
    if UNPAID.search(text) and not o.paid_evidence:
        gates.append("unpaid work")
    if FRAUD.search(text):
        gates.append("fraud indicator")
    if o.opportunity_type == "ACTIVE_REQUIREMENT" and pub and (today - pub).days > window_days:
        gates.append(f"older than {window_days} days")
    for g in gates:
        if g not in flags:
            flags.append(g)

    fresh = freshness_points(pub, today, window_days)
    best_fit = max(LEVEL_PTS[o.personal_fit], LEVEL_PTS[o.agency_fit])
    intent = LEVEL_PTS[o.buying_intent]
    paid = 1.0 if o.paid_evidence else (0.5 if o.budget_text else 0.2)
    contact = 1.0 if o.contact_channels else 0.3
    # Different weights per opportunity type: a signal is not judged like a live requirement.
    weights = {
        "ACTIVE_REQUIREMENT": dict(intent=35, fit=20, fresh=20, paid=15, contact=10),
        "EMERGING_SIGNAL": dict(intent=25, fit=30, fresh=30, paid=5, contact=10),
        "ICP_PROSPECT": dict(intent=15, fit=50, fresh=10, paid=5, contact=20),
    }[o.opportunity_type]
    parts = {"buying_intent": intent, "service_fit": best_fit, "freshness": fresh, "paid": paid, "contact": contact}
    keymap = {"buying_intent": "intent", "service_fit": "fit", "freshness": "fresh", "paid": "paid", "contact": "contact"}
    breakdown = {k: round(v * weights[keymap[k]], 1) for k, v in parts.items()}
    score = round(sum(breakdown.values()))
    if gates:  # hard gates cap the score; a model's enthusiasm cannot lift it
        score = min(score, 20)
        breakdown["gates"] = gates

    p, a = o.personal_fit in ("high", "medium"), o.agency_fit in ("high", "medium")
    fulfillment = "BOTH" if p and a else "PERSONAL" if p else "AGENCY" if a else "NEEDS_REVIEW"
    # The system never auto-VERIFIES: that needs an independent verification task or a human.
    verification = "PARTIALLY_VERIFIED" if has_evidence and pub else "UNVERIFIED"
    return dict(score=score, score_breakdown=breakdown, red_flags=flags, opportunity_state=state,
                fulfillment=fulfillment, verification_status=verification)


def ingest_report(con, report: ResearchReport, task_id: str | None, provider: str,
                  window_days: int = 60, today: date | None = None, is_mock: bool = False) -> dict:
    today = today or date.today()
    stats = {"received": len(report.opportunities), "inserted": 0, "updated": 0,
             "duplicate_candidates": 0, "rejected_by_agent": len(report.rejected)}
    for o in report.opportunities:
        key = canonical_url(o.source_url)
        a = assess(o, today, window_days)
        existing = db.row(con.execute("SELECT * FROM leads WHERE canonical_url=? OR id=(SELECT lead_id FROM "
                                      "lead_aliases WHERE canonical_url=?)", (key, key)).fetchone())
        ts = db.now()
        if existing:
            lead_id = existing["id"]
            agents = sorted(set(existing["agents"]) | {provider})
            # Merge: keep human-set states, union flags, never silently drop prior evidence.
            flags = list(dict.fromkeys(existing["red_flags"] + a["red_flags"]))
            con.execute("UPDATE leads SET agents=?, red_flags=?, updated_at=?, "
                        "publication_date=COALESCE(publication_date, ?), deadline=COALESCE(deadline, ?), "
                        "budget_text=COALESCE(budget_text, ?), genre=COALESCE(genre, ?), engine=COALESCE(engine, ?), "
                        "platform=CASE WHEN COALESCE(platform,'unknown')='unknown' THEN ? ELSE platform END, "
                        "project_size=CASE WHEN COALESCE(project_size,'unknown')='unknown' THEN ? ELSE project_size END "
                        "WHERE id=?",
                        (json.dumps(agents), json.dumps(flags), ts, o.publication_date, o.deadline,
                         o.budget_text, o.genre, o.engine, o.platform, o.project_size, lead_id))
            stats["updated"] += 1
            db.audit(con, "lead", lead_id, "seen_again", {"task_id": task_id, "provider": provider})
        else:
            cur = con.execute(
                """INSERT INTO leads(canonical_url, opportunity_type, title, company, buyer, industry, country, website,
                service, description, budget_text, source_platform, source_url, publication_date, deadline,
                buying_intent, personal_fit, agency_fit, fulfillment, verification_status, opportunity_state,
                qualification_reason, signal_explanation, alternative_explanations, contact_channels, red_flags,
                missing_info, next_action, score, score_breakdown, first_task_id, agents, is_mock, created_at, updated_at,
                platform, genre, engine, project_size)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (key, o.opportunity_type, o.title, o.company, o.buyer, o.industry, o.country, o.website,
                 o.service, o.description, o.budget_text, o.source_platform, o.source_url, o.publication_date,
                 o.deadline, o.buying_intent, o.personal_fit, o.agency_fit, a["fulfillment"],
                 a["verification_status"], a["opportunity_state"], o.fit_reason, o.signal_explanation,
                 o.alternative_explanations, json.dumps(o.contact_channels), json.dumps(a["red_flags"]),
                 json.dumps(o.missing_information), o.recommended_next_action, a["score"],
                 json.dumps(a["score_breakdown"]), task_id, json.dumps([provider]), int(is_mock), ts, ts,
                 o.platform, o.genre, o.engine, o.project_size))
            lead_id = cur.lastrowid
            stats["inserted"] += 1
            db.audit(con, "lead", lead_id, "created", {"task_id": task_id, "provider": provider})
            stats["duplicate_candidates"] += _flag_duplicates(con, lead_id, o)
        if task_id:  # which searches found this lead, including re-finds of known leads
            con.execute("INSERT OR IGNORE INTO lead_tasks(lead_id, task_id) VALUES (?,?)", (lead_id, task_id))
        if o.evidence_quote.strip():
            con.execute("INSERT OR IGNORE INTO evidence(lead_id, task_id, provider, source_url, quote, paid_evidence,"
                        " captured_at) VALUES (?,?,?,?,?,?,?)",
                        (lead_id, task_id, provider, o.source_url, o.evidence_quote.strip(), o.paid_evidence, ts))
    for r in report.rejected:
        if not con.execute("SELECT 1 FROM rejections WHERE task_id IS ? AND source_url IS ? AND reason=?",
                           (task_id, r.source_url, r.reason)).fetchone():
            con.execute("INSERT INTO rejections(task_id, source_url, reason, ts) VALUES (?,?,?,?)",
                        (task_id, r.source_url, r.reason, db.now()))
    con.commit()
    return stats


def _flag_duplicates(con, lead_id: int, o: Opportunity) -> int:
    """Cross-source duplicates are only *candidates*; a human merges them."""
    comp = norm_company(o.company or o.buyer)
    if len(comp) < 3:
        return 0
    n = 0
    for r in con.execute("SELECT id, company, buyer FROM leads WHERE id != ? AND opportunity_type = ?",
                         (lead_id, o.opportunity_type)):
        if norm_company(r["company"] or r["buyer"]) == comp:
            con.execute("INSERT OR IGNORE INTO duplicate_candidates(lead_id, other_lead_id, reason) VALUES (?,?,?)",
                        (lead_id, r["id"], f"same company '{o.company or o.buyer}' and opportunity type"))
            n += 1
    return n


# ---- Legacy import: "Global Lead Report Standard v1.0" (COMMUNITY_LEADS.json) ----

_INTENT = {"HOT": "high", "WARM": "medium", "COLD": "low"}


def from_global_standard_v1(doc: dict) -> ResearchReport:
    if doc.get("standard") != "Global Lead Report Standard v1.0":
        raise ValueError("not a Global Lead Report Standard v1.0 document")
    opps = []
    for L in doc.get("leads", []):
        b = L.get("budget") or {}
        budget = " ".join(str(x) for x in (b.get("amount"), b.get("currency")) if x) or b.get("note")
        agency = (L.get("agency_can_pursue") or "").lower()
        pub = L.get("publication_date") or ""
        opps.append(Opportunity(
            opportunity_type="ACTIVE_REQUIREMENT",
            title=L.get("required_service") or L.get("company_name") or "Untitled",
            company=L.get("company_name"), buyer=L.get("company_name"),
            industry=L.get("industry"), country=_known(L.get("country")),
            website=_known(L.get("official_website")),
            service=L.get("required_service") or "", description=L.get("project_description") or "",
            budget_text=budget, source_url=L["source_url"], source_platform=L.get("source_platform") or "",
            publication_date=pub if parse_date(pub) else None,
            deadline=L.get("application_deadline"),
            evidence_quote=L.get("supporting_evidence") or "",
            paid_evidence=b.get("note") if "paid" in (b.get("note") or "").lower() else None,
            buying_intent=_INTENT.get(L.get("intent_classification"), "unknown"),
            agency_fit="medium" if agency.startswith(("yes", "technically")) else "low" if agency else "unknown",
            fit_reason=L.get("qualification_reason") or "",
            contact_channels=[c for c in [L.get("contact_channel"), L.get("contact_url")] if c],
            red_flags=L.get("red_flags") or [],
            # v1.0 stored a researcher's summary, not a verbatim source excerpt
            missing_information=["verbatim source quote (legacy report stores a summary)"],
            recommended_next_action=L.get("next_action") or "",
        ))
    rej = [{"source_url": r.get("source_url"), "reason": r.get("reason", "")} for r in doc.get("rejected", [])]
    return ResearchReport(opportunities=opps, rejected=rej, notes=f"Imported from {doc.get('standard')}")


def _known(v):
    return None if not v or str(v).lower().startswith("not ") else v
