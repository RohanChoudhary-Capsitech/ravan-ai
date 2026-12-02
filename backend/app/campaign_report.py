"""The standard RAVAN research report for a campaign (a collection of saved searches), as Markdown.

Built only from stored rows: what was searched, what was found and how well it is evidenced, what was rejected and
why, sources that could not be reached, duplicates, and recommended next steps. Nothing is estimated.
"""
from collections import Counter
from datetime import datetime, timezone

from . import business, db

TYPES = [("ACTIVE_REQUIREMENT", "Needs services now (active requirements)"),
         ("ICP_PROSPECT", "Potential customers"),
         ("EMERGING_SIGNAL", "Future opportunities (signals, not confirmed requirements)")]
# research targets from the campaign brief; fewer genuine results is an acceptable outcome
TARGETS = {"Mobile Gaming Clients": {"ACTIVE_REQUIREMENT": 10, "ICP_PROSPECT": 10, "EMERGING_SIGNAL": 10}}
PLATFORM = {"android": "Android", "ios": "iOS", "both": "Android + iOS", "other": "Not mobile"}
QUOTE = {"match": "quote found", "partial": "similar words", "not_found": "QUOTE NOT FOUND", "cannot_check": "not checkable"}


def _cell(v) -> str:
    return (str(v) if v not in (None, "", "unknown") else "—").replace("|", "/").replace("\n", " ")[:120]


def build(con, collection: str) -> str:
    camps = db.rows(con.execute("SELECT * FROM campaigns WHERE collection=? ORDER BY id", (collection,)))
    if not camps:
        raise KeyError(collection)
    ids = [c["id"] for c in camps]
    q = ",".join("?" * len(ids))
    tasks = db.rows(con.execute(f"SELECT * FROM tasks WHERE campaign_id IN ({q}) ORDER BY created_at", ids))
    tids = [t["id"] for t in tasks] or [""]
    tq = ",".join("?" * len(tids))
    leads = db.rows(con.execute(f"SELECT * FROM leads WHERE is_mock=0 AND id IN (SELECT lead_id FROM lead_tasks "
                                f"WHERE task_id IN ({tq})) ORDER BY COALESCE(score_override, score) DESC", tids))
    for l in leads:
        l["priority"] = business.priority(l)
        l["quotes"] = [r[0] for r in con.execute("SELECT check_status FROM evidence WHERE lead_id=?", (l["id"],))]
    ok = [t for t in tasks if t["status"] == "succeeded"]
    out = [f"# RAVAN AI research report: {collection}",
           f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} from this computer's database. "
           "Every number below is counted from stored results; nothing is estimated.", ""]

    out += ["## Searches", "| Saved search | Runs | Last run | Researchers (status) | New | Already known | Excluded |",
            "|---|---|---|---|---|---|---|"]
    for c in camps:
        ts = [t for t in tasks if t["campaign_id"] == c["id"]]
        st = Counter(f"{t['provider']} {t['status']}" for t in ts)
        out.append(f"| {c['name']} | {len({t['batch_id'] for t in ts})} | {_cell((c['last_run_at'] or '')[:16])} | "
                   f"{_cell(', '.join(f'{k} x{v}' for k, v in st.items()))} | "
                   f"{sum(t['stats'].get('inserted') or 0 for t in ts)} | {sum(t['stats'].get('updated') or 0 for t in ts)} | "
                   f"{sum(t['stats'].get('rejected_by_agent') or 0 for t in ts)} |")
    if not tasks:
        out.append("\nNo search in this campaign has been run yet.")
    failed = [t for t in tasks if t["status"] not in ("succeeded", "queued", "running")]
    if failed:
        out += ["", "Searches that did not finish: " + "; ".join(f"{t['provider']} ({t['status']}: "
                                                               f"{_cell(t['failure_reason'])})" for t in failed)]

    target = TARGETS.get(collection, {})
    out += ["", "## Results against the research targets", "| Type | Found | Target | High priority | Quote found on source |",
            "|---|---|---|---|---|"]
    for key, label in TYPES:
        ls = [l for l in leads if l["opportunity_type"] == key]
        out.append(f"| {label} | {len(ls)} | {target.get(key, '—')} | {sum(l['priority'] == 'high' for l in ls)} | "
                   f"{sum('match' in l['quotes'] for l in ls)} |")
    if target:
        out.append("\nTargets are research goals, not quotas: fewer genuine results are reported rather than padded.")

    for key, label in TYPES:
        ls = [l for l in leads if l["opportunity_type"] == key]
        out += ["", f"## {label}"]
        if not ls:
            out.append("None found.")
            continue
        out += ["| Priority | Client | Need | Platform | Genre / engine | Budget | Country | Checks | Found by | Source |",
                "|---|---|---|---|---|---|---|---|---|---|"]
        for l in ls:
            checks = ", ".join(sorted({QUOTE.get(s or "", "not checked") for s in l["quotes"]}) or ["no quote"])
            if l["second_check"]:
                checks += f"; 2nd AI: {l['second_check']}"
            gen = " / ".join(x for x in (l["genre"], l["engine"]) if x)
            out.append(f"| {l['priority']} | {_cell(l['company'] or l['buyer'])} | {_cell(l['service'] or l['title'])} | "
                       f"{_cell(PLATFORM.get(l['platform'] or '', None))} | {_cell(gen)} | {_cell(l['budget_text'])} | "
                       f"{_cell(l['country'])} | {checks} | {', '.join(l['agents'])} | {l['source_url']} |")

    flagged = [(l, r) for l in leads for r in l["red_flags"]]
    if flagged:
        out += ["", "## Red flags"] + [f"- {_cell(l['company'] or l['title'])}: {r}" for l, r in flagged]

    srcs = sorted({s for t in ok for s in (t["stats"].get("sources_searched") or [])})
    lims = sorted({s for t in ok for s in (t["stats"].get("access_limitations") or [])})
    out += ["", "## Source coverage", f"{len(srcs)} sources searched: " + ("; ".join(srcs) if srcs else "none recorded"),
            "", f"### Sources that could not be reached ({len(lims)})"] + ([f"- {s}" for s in lims] or ["None reported."])

    rej = con.execute(f"SELECT source_url, reason FROM rejections WHERE task_id IN ({tq}) ORDER BY id", tids).fetchall()
    out += ["", f"## Rejected candidates ({len(rej)})", "Items the researchers looked at and excluded, with their reason."]
    out += [f"- {_cell(r[1])}" + (f" ({r[0]})" if r[0] else "") for r in rej] or ["None."]

    lids = [l["id"] for l in leads] or [0]
    lq = ",".join("?" * len(lids))
    dups = con.execute(f"SELECT d.status, a.company, a.title, b.title FROM duplicate_candidates d JOIN leads a ON "
                       f"a.id=d.lead_id JOIN leads b ON b.id=d.other_lead_id WHERE d.lead_id IN ({lq}) OR "
                       f"d.other_lead_id IN ({lq})", lids + lids).fetchall()
    out += ["", f"## Possible duplicates ({len(dups)})"]
    out += [f"- {_cell(d[1])}: \"{_cell(d[2])}\" and \"{_cell(d[3])}\" ({d[0]})" for d in dups] or \
        ["None. (The same page found by both researchers is merged automatically and counted once.)"]

    todo = [a for a in business.actions(con) if a["lead_id"] in set(lids)]
    out += ["", "## Recommended actions"]
    out += [f"- {a['title']}: {_cell(a.get('company'))} — {a['why']}" for a in todo[:15]] or \
        [f"- {_cell(l['company'] or l['title'])}: {l['next_action']}" for l in leads if l["priority"] == "high"][:15] or \
        ["Nothing urgent. Review the potential customers and run the searches again later."]

    out += ["", "## Limitations",
            "- Results come from AI researchers using public web search. Quotes are checked automatically against the "
            "source page where possible; nothing is marked 'checked by you' until you check it.",
            "- Future opportunities are signals (funding, launches, hiring), not confirmed outsourcing requirements.",
            "- Logged-in sites (LinkedIn, Discord, X) are only seen through public search results.",
            "- No message has been sent to anyone. Outreach drafts are prepared on request and sent by you."]
    return "\n".join(out) + "\n"
