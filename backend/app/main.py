"""RAVAN AI local API. Binds to loopback only (see scripts/start.ps1)."""
import asyncio
import subprocess
import sys
import os
import re
import json
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Body, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from . import backup, business, campaign_report, campaigns, db, ingest, merge, quotecheck, runner, usage, verify
from .providers import PROVIDERS
import csv
import io
import urllib.parse
import uuid

from .schemas import CampaignCreate, CampaignPatch, LeadPatch, LinkAdd, NoteCreate, Profile, SearchCreate, Settings, TaskCreate

con = db.PerThread()


@asynccontextmanager
async def lifespan(app):
    db.init(con)
    runner.recover_interrupted(con)
    campaigns.seed(con)
    try:
        backup.auto_daily()
    except Exception as e:  # a failed backup must never stop the app from starting
        print(f"daily backup skipped: {e}")
    stop = campaigns.start_scheduler(con, _team_search) if os.environ.get("RAVAN_SCHEDULER") != "0" else None
    yield
    if stop:
        stop.set()


app = FastAPI(title="RAVAN AI", version="0.1.0", lifespan=lifespan)
# Reject non-local Host headers (DNS-rebinding protection for a loopback service).
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])
app.add_middleware(CORSMiddleware, allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
                   allow_methods=["*"], allow_headers=["*"])


def _404(x, what="not found"):
    if x is None:
        raise HTTPException(404, what)
    return x


@app.get("/api/health")
def health():
    return {"ok": True, "db": str(db.DB_PATH)}


# ---- Agents ----
_agent_cache: dict = {"t": 0, "v": None}


@app.post("/api/agents/{pid}/login")
def agent_login(pid: str, confirm: bool = Body(..., embed=True)):
    """Open the tool's OWN sign-in (e.g. `codex login`) in a new window on this computer. The owner signs in on the
    provider's page; RAVAN never sees a password or token. The JSON body keeps other websites from triggering it."""
    p = PROVIDERS.get(pid)
    argv = p.login_argv() if p and confirm else None
    if not argv:
        raise HTTPException(404, "That AI researcher is not installed on this computer.")
    if sys.platform != "win32":
        raise HTTPException(400, f"Run this in a terminal: {' '.join(argv)}")
    subprocess.Popen(argv, creationflags=subprocess.CREATE_NEW_CONSOLE)
    _agent_cache["t"] = 0  # re-check sign-in status on the next look
    return {"started": True, "command": f"{Path(argv[0]).stem} {' '.join(argv[1:])}".strip()}


@app.get("/api/agents")
def agents(refresh: bool = False):
    if refresh or not _agent_cache["v"] or time.time() - _agent_cache["t"] > 300:
        out = []
        for p in PROVIDERS.values():
            info = p.check_availability()
            info["capabilities"] = p.get_capabilities().__dict__
            last = db.row(con.execute("SELECT id, status, finished_at, failure_reason FROM tasks WHERE provider=? "
                                      "ORDER BY created_at DESC LIMIT 1", (p.id,)).fetchone())
            info["last_task"] = last
            out.append(info)
        _agent_cache.update(t=time.time(), v=out)
    return _agent_cache["v"]


# ---- Profiles ----
@app.get("/api/profiles/{pid}")
def get_profile(pid: str):
    if pid not in ("personal", "agency"):
        raise HTTPException(404)
    r = db.row(con.execute("SELECT data, updated_at FROM profiles WHERE id=?", (pid,)).fetchone())
    return {"id": pid, "data": Profile(**(r["data"] if r else {})).model_dump(), "updated_at": r and r["updated_at"]}


@app.put("/api/profiles/{pid}")
def put_profile(pid: str, p: Profile):
    if pid not in ("personal", "agency"):
        raise HTTPException(404)
    con.execute("INSERT INTO profiles(id, data, updated_at) VALUES (?,?,?) "
                "ON CONFLICT(id) DO UPDATE SET data=excluded.data, updated_at=excluded.updated_at",
                (pid, p.model_dump_json(), db.now()))
    db.audit(con, "profile", pid, "updated")
    con.commit()
    return get_profile(pid)


# ---- Tasks ----
@app.post("/api/tasks", status_code=201)
def create_task(req: TaskCreate):
    try:
        return runner.create(con, req)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/tasks")
def list_tasks(limit: int = Query(50, le=500)):
    return db.rows(con.execute("SELECT * FROM tasks ORDER BY created_at DESC LIMIT ?", (limit,)))


@app.get("/api/tasks/{tid}")
def get_task(tid: str):
    t = _404(db.row(con.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()))
    t["events"] = db.rows(con.execute("SELECT * FROM task_events WHERE task_id=? ORDER BY id", (tid,)))
    t["leads"] = db.rows(con.execute("SELECT DISTINCT l.id, l.title, l.opportunity_type, l.score FROM leads l "
                                     "JOIN lead_tasks e ON e.lead_id=l.id WHERE e.task_id=?", (tid,)))
    t["rejections"] = db.rows(con.execute("SELECT source_url, reason FROM rejections WHERE task_id=?", (tid,)))
    return t


@app.post("/api/tasks/{tid}/cancel")
def cancel_task(tid: str):
    if not runner.cancel(con, tid):
        raise HTTPException(409, "task is not running in this server process")
    return {"ok": True}


@app.post("/api/tasks/{tid}/retry", status_code=201)
def retry_task(tid: str):
    t = _404(db.row(con.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()))
    if t["engine"] == "import":
        raise HTTPException(400, "imports cannot be retried")
    try:
        req = TaskCreate(objective=t["objective"], engine=t["engine"], provider=t["provider"],
                         profile_scope=t["profile_scope"], allowed_sources=t["allowed_sources"],
                         freshness_days=t["freshness_days"], timeout_s=t["timeout_s"])
    except ValidationError:  # searches from before 2026-12-03 could name sources ("Bluesky") instead of websites
        raise HTTPException(400, "This old search lists its sources by name, not by website address. "
                                 "Start a new search instead.")
    return create_task(req)


@app.get("/api/tasks/{tid}/stream")
async def stream_task(tid: str, after: int = 0):
    """Server-Sent Events of real task_events rows; closes when the task reaches a final state."""
    _404(con.execute("SELECT 1 FROM tasks WHERE id=?", (tid,)).fetchone())

    async def gen():
        last = after
        while True:
            evs = db.rows(con.execute("SELECT * FROM task_events WHERE task_id=? AND id>? ORDER BY id", (tid, last)))
            for e in evs:
                last = e["id"]
                yield f"id: {e['id']}\ndata: {json.dumps(e)}\n\n"
            status = con.execute("SELECT status FROM tasks WHERE id=?", (tid,)).fetchone()["status"]
            if status not in ("queued", "running"):
                yield f"event: done\ndata: {json.dumps({'status': status})}\n\n"
                return
            await asyncio.sleep(1)

    return StreamingResponse(gen(), media_type="text/event-stream")


# ---- Import (manual / native-workflow adapter) ----
@app.post("/api/import", status_code=201)
def import_report(payload: dict = Body(...), provider: str = "manual", mock: bool = False):
    try:
        return runner.import_report(con, payload, provider=provider, is_mock=mock)
    except (ValidationError, ValueError, KeyError) as e:
        raise HTTPException(422, f"invalid report: {e}")


# ---- Leads ----
LEAD_SORTS = {"score": "COALESCE(score_override, score) DESC", "newest": "created_at DESC",
              "published": "publication_date DESC", "deadline": "deadline ASC"}


def _with_priority(leads):
    for l in leads:
        l["priority"] = business.priority(l)
    return leads


STAGE_GROUPS = {"contacted": business.IN_PROGRESS + ("WON", "LOST"), "interested": business.INTERESTED,
                "open": business.OPEN_STAGES}


@app.get("/api/leads")
def list_leads(type: str | None = None, fulfillment: str | None = None, verification: str | None = None,
               stage: str | None = None, state: str | None = None, agent: str | None = None, q: str | None = None,
               priority: str | None = None, stage_group: str | None = None, task: str | None = None,
               platform: str | None = None, engine: str | None = None, genre: str | None = None,
               service: str | None = None, country: str | None = None, project_size: str | None = None,
               budget: str | None = None, campaign: int | None = None,
               include_mock: bool = False, sort: str = "score", limit: int = Query(500, le=2000)):
    where, args = [], []
    if platform in ("android", "ios"):  # a game for "both" is also an Android (and an iOS) game
        where.append("platform IN (?, 'both')")
        args.append(platform)
    elif platform:
        where.append("platform=?")
        args.append(platform)
    for col, val in (("engine", engine), ("genre", genre), ("service", service), ("country", country)):
        if val:  # free text from a dropdown of stored values or typed: case-insensitive contains
            where.append(f"{col} LIKE ?")
            args.append(f"%{val}%")
    if project_size:
        where.append("project_size=?")
        args.append(project_size)
    if budget == "stated":
        where.append("budget_text IS NOT NULL AND budget_text != ''")
    if campaign is not None:
        where.append("id IN (SELECT lead_id FROM lead_tasks WHERE task_id IN (SELECT id FROM tasks WHERE campaign_id IN "
                     "(SELECT id FROM campaigns WHERE id=? OR collection=(SELECT collection FROM campaigns WHERE id=?))))")
        args += [campaign, campaign]
    if stage_group in STAGE_GROUPS:
        where.append(f"sales_stage IN ({','.join('?' * len(STAGE_GROUPS[stage_group]))})")
        args += STAGE_GROUPS[stage_group]
    if task:
        where.append("id IN (SELECT lead_id FROM lead_tasks WHERE task_id IN "
                     "(SELECT id FROM tasks WHERE id=? OR batch_id=?))")
        args += [task, task]
    for col, val in (("opportunity_type", type), ("fulfillment", fulfillment), ("verification_status", verification),
                     ("sales_stage", stage), ("opportunity_state", state)):
        if val:
            where.append(f"{col}=?")
            args.append(val)
    if agent:
        where.append("agents LIKE ?")
        args.append(f'%"{agent}"%')
    if q:
        where.append("(title LIKE ? OR company LIKE ? OR service LIKE ? OR description LIKE ? OR country LIKE ?)")
        args += [f"%{q}%"] * 5
    if not include_mock:
        where.append("is_mock=0")
    sql = ("SELECT *, (SELECT group_concat(DISTINCT check_status) FROM evidence e WHERE e.lead_id=leads.id) "
           "AS quote_checks FROM leads") + (" WHERE " + " AND ".join(where) if where else "")
    sql += f" ORDER BY {LEAD_SORTS.get(sort, LEAD_SORTS['score'])} LIMIT ?"
    leads = _with_priority(db.rows(con.execute(sql, (*args, limit))))
    if priority:  # computed in Python because hard gates live in score_breakdown JSON
        leads = [l for l in leads if l["priority"] in priority.split(",")]
    return leads


@app.get("/api/leads/facets")
def lead_facets():
    """Values that exist in the data, for filter dropdowns (no fixed lists to go stale)."""
    def distinct(col):
        return [r[0] for r in con.execute(f"SELECT DISTINCT {col} FROM leads WHERE is_mock=0 AND {col} IS NOT NULL "
                                          f"AND {col} NOT IN ('', 'unknown') ORDER BY 1 COLLATE NOCASE")]
    return {c: distinct(c) for c in ("platform", "engine", "genre", "country", "project_size")}


@app.get("/api/leads/{lid}")
def get_lead(lid: int):
    lead = _404(db.row(con.execute("SELECT * FROM leads WHERE id=?", (lid,)).fetchone()))
    lead["evidence"] = db.rows(con.execute("SELECT * FROM evidence WHERE lead_id=? ORDER BY id", (lid,)))
    lead["notes"] = db.rows(con.execute("SELECT * FROM notes WHERE lead_id=? ORDER BY id DESC", (lid,)))
    lead["duplicates"] = db.rows(con.execute(
        "SELECT d.*, l.title AS other_title FROM duplicate_candidates d JOIN leads l ON l.id = "
        "CASE WHEN d.lead_id=? THEN d.other_lead_id ELSE d.lead_id END "
        "WHERE (d.lead_id=? OR d.other_lead_id=?) AND d.status='open'", (lid, lid, lid)))
    lead["history"] = db.rows(con.execute("SELECT * FROM audit WHERE entity='lead' AND entity_id=? ORDER BY id DESC",
                                          (str(lid),)))
    lead["priority"] = business.priority(lead)
    return lead


@app.post("/api/leads/from-link", status_code=201)
def add_from_link(body: LinkAdd):
    """The owner pastes a post they found (LinkedIn needs a login, so RAVAN's researchers can't read it).
    It goes through the normal import, so it is scored, de-duplicated and marked 'Found by: You'."""
    text = body.text.strip()
    title = next(l.strip() for l in text.splitlines() if l.strip())
    host = (urllib.parse.urlsplit(body.url).hostname or "").removeprefix("www.")
    report = {"notes": f"added by you from {host}", "opportunities": [{
        "opportunity_type": body.opportunity_type, "title": title[:120], "description": text,
        "source_url": body.url, "source_platform": host, "evidence_quote": text[:2000],
        "contact_channels": list(dict.fromkeys(re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", text)))[:5],
        "missing_information": ["Added by you from a pasted link: who the buyer is, the budget and whether it is "
                                "still open have not been checked. Use 'Second opinion' to have an AI check it."]}]}
    stats = runner.import_report(con, report, provider="you")
    lid = con.execute("SELECT id FROM leads WHERE canonical_url=? OR id=(SELECT lead_id FROM lead_aliases WHERE "
                      "canonical_url=?)", (ingest.canonical_url(body.url),) * 2).fetchone()[0]
    return {"lead_id": lid, "already_known": stats["updated"] > 0}


@app.post("/api/leads/{lid}/reverify", status_code=201)
def reverify(lid: int, provider: str | None = Body(None, embed=True)):
    """Ask a researcher that did NOT find this lead to check it independently."""
    lead = _404(db.row(con.execute("SELECT * FROM leads WHERE id=?", (lid,)).fetchone()))
    if con.execute("SELECT 1 FROM tasks WHERE engine='verification' AND target_lead_id=? AND status IN "
                   "('queued','running')", (lid,)).fetchone():
        raise HTTPException(409, "A second check of this client is already running.")
    team = sorted(_research_team(None), key=lambda p: not PROVIDERS[p].get_capabilities().checks_only)  # checkers first
    who = verify.pick_verifier(lead["agents"], team, provider)
    if not who:
        raise HTTPException(409, "No other AI researcher is available: every ready researcher already found this "
                                 "client, so a second opinion would not be independent.")
    return runner.create(con, TaskCreate(objective=f"Second check of client #{lid}: {lead['title']}"[:4000],
                                         engine="verification", provider=who, target_lead_id=lid,
                                         freshness_days=730, timeout_s=900))


@app.post("/api/leads/{lid}/check-quotes")
def check_quotes(lid: int):
    _404(con.execute("SELECT 1 FROM leads WHERE id=?", (lid,)).fetchone())
    return quotecheck.check_evidence(con, lead_id=lid)


@app.post("/api/evidence/check")
def check_all_quotes(only_unchecked: bool = True):
    """Check every stored quote (runs in the request; a few seconds per source page)."""
    ids = [r[0] for r in con.execute("SELECT id FROM evidence" + (" WHERE check_status IS NULL" if only_unchecked else ""))]
    return quotecheck.check_evidence(con, ev_ids=ids)


@app.get("/api/leads/{lid}/draft")
def draft_template(lid: int):
    lead = _404(db.row(con.execute("SELECT * FROM leads WHERE id=?", (lid,)).fetchone()))
    return {"text": business.draft(con, lead), "kind": "template",
            "note": "Built only from your business profile and this opportunity. Fill any [brackets] before sending."}


@app.patch("/api/leads/{lid}")
def patch_lead(lid: int, p: LeadPatch):
    _404(con.execute("SELECT 1 FROM leads WHERE id=?", (lid,)).fetchone())
    changes = p.model_dump(exclude_unset=True)
    if changes.get("sales_stage") == "CONTACTED":
        db.audit(con, "lead", lid, "marked_contacted")
    if "score_override" in changes and changes["score_override"] is not None and not (changes.get("override_reason") or "").strip():
        raise HTTPException(422, "a score override needs a reason")
    if changes.get("verification_status") == "VERIFIED":
        changes["last_verified"] = db.now()
    if not changes:
        return get_lead(lid)
    sets = ", ".join(f"{k}=?" for k in changes)
    con.execute(f"UPDATE leads SET {sets}, updated_at=? WHERE id=?", (*changes.values(), db.now(), lid))
    db.audit(con, "lead", lid, "updated_by_owner", changes)
    con.commit()
    return get_lead(lid)


@app.post("/api/leads/{lid}/notes", status_code=201)
def add_note(lid: int, n: NoteCreate):
    _404(con.execute("SELECT 1 FROM leads WHERE id=?", (lid,)).fetchone())
    con.execute("INSERT INTO notes(lead_id, ts, text) VALUES (?,?,?)", (lid, db.now(), n.text))
    con.commit()
    return get_lead(lid)


@app.post("/api/duplicates/{did}/{action}")
def resolve_duplicate(did: int, action: str, keep: int | None = None):
    """dismissed = not the same client. merged = combine both into `keep` (default: the one found first)."""
    if action not in ("dismissed", "merged"):
        raise HTTPException(400)
    d = _404(db.row(con.execute("SELECT * FROM duplicate_candidates WHERE id=? AND status='open'", (did,)).fetchone()),
             "no open duplicate with this id")
    pair = (d["other_lead_id"], d["lead_id"])  # other_lead_id is the earlier lead
    if action == "dismissed":
        con.execute("UPDATE duplicate_candidates SET status='dismissed' WHERE id=?", (did,))
        db.audit(con, "lead", d["lead_id"], "not a duplicate", {"other_lead_id": d["other_lead_id"]})
        con.commit()
        return {"ok": True}
    keep = keep if keep is not None else pair[0]
    if keep not in pair:
        raise HTTPException(400, "keep must be one of the two clients")
    try:
        return merge.merge(con, keep, pair[1] if keep == pair[0] else pair[0])
    except merge.MergeError as e:
        raise HTTPException(400, str(e))


# ---- Overview: every number comes from stored rows ----
@app.get("/api/overview")
def overview():
    q = lambda sql, *a: con.execute(sql, a).fetchone()[0]
    by = lambda col: {r[0]: r[1] for r in con.execute(
        f"SELECT {col}, COUNT(*) FROM leads WHERE is_mock=0 GROUP BY {col}")}
    leads = _with_priority(db.rows(con.execute("SELECT * FROM leads WHERE is_mock=0")))
    return {
        "high_priority": sum(l["priority"] == "high" for l in leads),
        "contacted": sum(l["sales_stage"] in STAGE_GROUPS["contacted"] for l in leads),
        "interested": sum(l["sales_stage"] in business.INTERESTED for l in leads),
        "won": sum(l["sales_stage"] == "WON" for l in leads),
        "known_value": business.known_value(leads),
        "leads_total": q("SELECT COUNT(*) FROM leads WHERE is_mock=0"),
        "by_type": by("opportunity_type"), "by_fulfillment": by("fulfillment"),
        "by_verification": by("verification_status"), "by_stage": by("sales_stage"),
        "needs_review": q("SELECT COUNT(*) FROM leads WHERE is_mock=0 AND sales_stage='DISCOVERED' "
                          "AND verification_status!='REJECTED'"),
        "open_duplicates": q("SELECT COUNT(*) FROM duplicate_candidates WHERE status='open'"),
        "tasks_running": q("SELECT COUNT(*) FROM tasks WHERE status IN ('queued','running')"),
        "recent_tasks": db.rows(con.execute("SELECT id, engine, provider, status, created_at, stats FROM tasks "
                                            "ORDER BY created_at DESC LIMIT 6")),
        "top_leads": db.rows(con.execute("SELECT id, title, company, opportunity_type, fulfillment, "
                                         "COALESCE(score_override, score) AS score, verification_status FROM leads "
                                         "WHERE is_mock=0 AND sales_stage NOT IN ('ARCHIVED','LOST') AND "
                                         "verification_status!='REJECTED' ORDER BY 6 DESC LIMIT 6")),
    }


# ---- Business view ----
@app.get("/api/settings")
def get_settings():
    stored = {k: business.setting(con, k) for k in Settings.model_fields}
    return Settings(**{k: v for k, v in stored.items() if v is not None}).model_dump()


@app.put("/api/settings")
def put_settings(st: Settings):
    for k, v in st.model_dump(exclude_unset=True).items():  # only what was sent; other settings are kept
        con.execute("INSERT INTO settings(key, value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                    (k, json.dumps(v)))
    con.commit()
    return get_settings()


def _research_team(requested: list[str] | None) -> list[str]:
    """Agents whose web research is confirmed and that are installed."""
    paused = business.setting(con, "paused_agents") or []
    ids = [p.id for p in PROVIDERS.values()
           if p.get_capabilities().web_research == "yes" and p.executable() and p.id not in paused]
    return [i for i in ids if i in requested] if requested else ids


def _team_search(c, objective, engine, allowed_sources, freshness_days, campaign_id=None, providers=None,
                 playbook=None):
    team = _research_team(providers)
    if not providers:  # slow checkers only search when nobody else can
        team = [p for p in team if not PROVIDERS[p].get_capabilities().checks_only] or team
    if not team:
        raise HTTPException(503, "Research is temporarily unavailable: no research agent is installed and ready.")
    mode = business.setting(c, "work_mode", "both")
    scope = {"personal": "personal", "agency": "agency"}.get(mode, "combined")
    batch = "S" + time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4]
    tasks = [runner.create(c, TaskCreate(objective=objective, engine=engine, provider=p, profile_scope=scope,
                                         allowed_sources=allowed_sources, freshness_days=freshness_days,
                                         playbook=playbook),
                           batch_id=batch, campaign_id=campaign_id) for p in team]
    return {"batch_id": batch, "tasks": tasks}


@app.post("/api/searches", status_code=201)
def start_search(req: SearchCreate):
    return _team_search(con, req.objective, req.engine, req.allowed_sources, req.freshness_days, providers=req.providers)


# ---- Saved searches (campaigns) ----
def _campaign(cid: int) -> dict:
    return _404(next((c for c in campaigns.list_all(con) if c["id"] == cid), None))


@app.get("/api/campaigns")
def list_campaigns():
    return campaigns.list_all(con)


@app.get("/api/campaigns/report.md")
def campaign_report_md(collection: str):
    try:
        text = campaign_report.build(con, collection)
    except KeyError:
        raise HTTPException(404, "no campaign with this name")
    fname = "ravan-report-" + "".join(ch if ch.isalnum() else "-" for ch in collection.lower()) + ".md"
    return PlainTextResponse(text, media_type="text/markdown; charset=utf-8",
                             headers={"Content-Disposition": f'attachment; filename="{fname}"'})


@app.post("/api/campaigns", status_code=201)
def create_campaign(req: CampaignCreate):
    cid = con.execute("INSERT INTO campaigns(name, engine, objective, allowed_sources, freshness_days, every_days, "
                      "created_at) VALUES (?,?,?,?,?,?,?)",
                      (req.name, req.engine, req.objective, json.dumps(req.allowed_sources), req.freshness_days,
                       req.every_days, db.now())).lastrowid
    db.audit(con, "campaign", cid, "created", req.model_dump())
    con.commit()
    if req.run_now:
        campaigns.run(con, _campaign(cid), _team_search)
    return _campaign(cid)


@app.patch("/api/campaigns/{cid}")
def patch_campaign(cid: int, p: CampaignPatch):
    _campaign(cid)
    changes = p.model_dump(exclude_none=True)
    for k, v in changes.items():  # keys come from the pydantic model, never from the request text
        con.execute(f"UPDATE campaigns SET {k}=? WHERE id=?", (int(v) if isinstance(v, bool) else v, cid))
    db.audit(con, "campaign", cid, "updated", changes)
    con.commit()
    return _campaign(cid)


@app.delete("/api/campaigns/{cid}", status_code=204)
def delete_campaign(cid: int):
    _campaign(cid)  # past searches and their clients are kept; only the saved search goes
    con.execute("DELETE FROM campaigns WHERE id=?", (cid,))
    db.audit(con, "campaign", cid, "deleted")
    con.commit()


@app.post("/api/campaigns/{cid}/run", status_code=201)
def run_campaign(cid: int):
    c = _campaign(cid)
    if c["running"]:
        raise HTTPException(409, "This saved search is already running.")
    return campaigns.run(con, c, _team_search)


@app.get("/api/searches")
def list_searches(limit: int = Query(10, ge=1, le=1000)):
    """Tasks grouped into searches (a team search = one batch; older single tasks = their own search)."""
    rows = db.rows(con.execute("SELECT * FROM tasks WHERE engine NOT IN ('import', 'verification') "
                               "ORDER BY created_at DESC LIMIT ?", (limit * 5,)))  # up to 5 researchers per search
    names = {r[0]: r[1] for r in con.execute("SELECT id, name FROM campaigns")}
    groups: dict[str, list] = {}
    for t in rows:
        groups.setdefault(t["batch_id"] or t["id"], []).append(t)
    out = []
    for key, ts in list(groups.items())[:limit]:
        active = [t for t in ts if t["status"] in ("queued", "running")]
        ok = [t for t in ts if t["status"] == "succeeded"]

        def union(k):
            return sorted({x for t in ok for x in (t["stats"].get(k) or [])})
        out.append({
            "id": key, "objective": ts[0]["objective"], "campaign": names.get(ts[0]["campaign_id"]), "engine": ts[0]["engine"], "created_at": ts[-1]["created_at"],
            "status": "running" if active else "done" if ok else "failed",
            "researchers": [{"task_id": t["id"], "provider": t["provider"], "status": t["status"], "stage": t["stage"],
                             "found": t["stats"].get("inserted"), "already_known": t["stats"].get("updated"),
                             "excluded": t["stats"].get("rejected_by_agent"), "duration_s": t["stats"].get("duration_s"),
                             "started_at": t["started_at"], "problem": t["failure_reason"],
                             # only Codex streams its searches; others report at the end (None = not observable)
                             "web_searches": con.execute("SELECT COUNT(*) FROM task_events WHERE task_id=? AND "
                                                         "message LIKE 'web search:%'", (t["id"],)).fetchone()[0]
                             if t["provider"] == "codex" else None} for t in ts],
            "new_clients": sum(t["stats"].get("inserted") or 0 for t in ok),
            "sources_searched": union("sources_searched"), "sources_unavailable": union("access_limitations"),
        })
    return out


@app.get("/api/backups")
def list_backups():
    return backup.list_all()


@app.post("/api/backups", status_code=201)
def make_backup():
    return backup.create("manual")


@app.post("/api/backups/{name}/restore")
def restore_backup(name: str):
    try:
        return backup.restore(name, con)
    except backup.RestoreError as e:
        raise HTTPException(409 if "running" in str(e) else 404 if "unknown" in str(e) else 400, str(e))


@app.get("/api/actions")
def recommended_actions():
    return business.actions(con)


@app.get("/api/report")
def get_report(days: int = Query(7, ge=1, le=365)):
    return business.report(con, days)


@app.get("/api/usage")
def get_usage(days: int = Query(7, ge=0, le=365)):
    """Per-AI usage from RAVAN's own records; days=0 means all time."""
    return usage.summary(con, days)


@app.get("/api/report/clients.csv")
def export_clients():
    """Business export: no logs, prompts or technical scores."""
    leads = _with_priority(db.rows(con.execute("SELECT * FROM leads WHERE is_mock=0 ORDER BY created_at DESC")))
    kind = {"ACTIVE_REQUIREMENT": "Needs services now", "EMERGING_SIGNAL": "Future opportunity",
            "ICP_PROSPECT": "Potential customer"}
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Client", "What they need", "Type", "Priority", "Budget", "Deadline", "Found on", "Published",
                "Discovered", "Checked", "Suitable for", "Sales progress", "Next step", "Source link"])
    for l in leads:
        w.writerow([l["company"] or l["buyer"] or "", l["service"] or l["title"], kind[l["opportunity_type"]],
                    l["priority"], l["budget_text"] or "Not disclosed", l["deadline"] or "", l["source_platform"] or "",
                    l["publication_date"] or "", l["created_at"][:10], l["verification_status"].replace("_", " ").lower(),
                    l["fulfillment"].replace("_", " ").lower(), l["sales_stage"].lower(), l["next_action"] or "",
                    l["source_url"]])
    return PlainTextResponse(buf.getvalue(), media_type="text/csv",
                             headers={"Content-Disposition": "attachment; filename=ravan-clients.csv"})


# ---- Frontend (built) ----
DIST = db.ROOT / "frontend" / "dist"
if DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        f = (DIST / path).resolve()
        if path and f.is_file() and DIST.resolve() in f.parents:
            return FileResponse(f)
        return FileResponse(DIST / "index.html")
