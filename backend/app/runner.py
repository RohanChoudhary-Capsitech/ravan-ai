"""Research task lifecycle: queued -> running -> succeeded | failed | cancelled | interrupted.

One worker thread per task drives one real CLI process. State lives in SQLite so a
restart shows exactly what happened; a task whose process died with the server is
marked 'interrupted' (never shown as running) and can be retried.
"""
import json
import subprocess
import sys
import threading
import time
import uuid
from datetime import date
from pathlib import Path

from pydantic import ValidationError

from . import db, ingest, quotecheck, verify
from .providers import PROVIDERS
from .schemas import Profile, Rejected, ResearchReport, TaskCreate

PROMPTS = db.ROOT / "prompts"
RUNS = db.ROOT / "workspace" / "runs"
_cancel: dict[str, threading.Event] = {}


def log(con, task_id, message, level="info"):
    con.execute("INSERT INTO task_events(task_id, ts, level, message) VALUES (?,?,?,?)",
                (task_id, db.now(), level, message[:4000]))
    con.commit()


def recover_interrupted(con):
    for r in con.execute("SELECT id FROM tasks WHERE status IN ('queued','running')").fetchall():
        con.execute("UPDATE tasks SET status='interrupted', finished_at=?, failure_reason=? WHERE id=?",
                    (db.now(), "server stopped while the task was active; process no longer tracked", r["id"]))
        log(con, r["id"], "marked interrupted on startup", "warn")
    con.commit()


def profile_facts(con, scope: str) -> str:
    ids = ["personal", "agency"] if scope == "combined" else [scope]
    out = {}
    for pid in ids:
        r = db.row(con.execute("SELECT data FROM profiles WHERE id=?", (pid,)).fetchone())
        data = Profile(**(r["data"] if r else {})).model_dump()
        out[pid] = {k: v for k, v in data.items() if v} or "NOT CONFIGURED (all unknown)"
    return json.dumps(out, indent=2, ensure_ascii=False)


def build_prompt(con, t: dict) -> str:
    sites = t["allowed_sources"]
    sources = ("ONLY these websites, chosen by the owner: " + ", ".join(sites) + ". Search them with site: filters "
               f"(for example site:{sites[0]} plus the buyer's words). Every source_url must be on one of them. "
               "This overrides every other source suggestion in these instructions, including LinkedIn. If a site "
               "needs a login or blocks you, say so in access_limitations; do not switch to other websites.") \
        if sites else "Any permitted public source."
    vals = dict(today=date.today().isoformat(), freshness_days=t["freshness_days"], objective=t["objective"],
                profile_facts=profile_facts(con, t["profile_scope"]), sources=sources)
    if t["engine"] == "verification":
        vals["lead"] = verify.lead_brief(con, t["target_lead_id"])
    common = (PROMPTS / "_common.md").read_text(encoding="utf-8")
    engine = (PROMPTS / f"{t['engine']}.md").read_text(encoding="utf-8")
    if t.get("playbook"):
        engine += "\n\n" + (PROMPTS / "playbooks" / f"{t['playbook']}.md").read_text(encoding="utf-8")
        vals["rev_share_rule"] = (
            "Revenue-share-only projects: the owner accepts them. Include them, but add the red flag "
            "'revenue share only, no guaranteed payment'." if _setting(con, "allow_rev_share", False) else
            "Unpaid and revenue-share-only projects (the owner has not enabled them).")
    # str.replace, not str.format: objectives may legitimately contain braces
    text = engine + "\n\n" + common
    for k, v in vals.items():
        text = text.replace("{" + k + "}", str(v))
    return text


def _setting(con, key, default):
    r = con.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return json.loads(r[0]) if r else default


def set_stage(con, tid, stage, message):
    """Stages mirror real step boundaries in _execute; the UI turns them into plain-language progress."""
    con.execute("UPDATE tasks SET stage=? WHERE id=?", (stage, tid))
    con.commit()
    log(con, tid, message)


def create(con, req: TaskCreate, batch_id: str | None = None, campaign_id: int | None = None) -> dict:
    if req.provider not in PROVIDERS:
        raise ValueError(f"unknown provider '{req.provider}'")
    if req.playbook and not (PROMPTS / "playbooks" / f"{req.playbook}.md").is_file():
        raise ValueError(f"unknown playbook '{req.playbook}'")
    if req.provider in _setting(con, "paused_agents", []):
        raise ValueError(f"{PROVIDERS[req.provider].name} is paused in Business Profile settings")
    if not PROVIDERS[req.provider].executable():
        raise ValueError(f"provider '{req.provider}' is not installed")
    tid = time.strftime("T%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    con.execute("""INSERT INTO tasks(id, objective, engine, provider, profile_scope, allowed_sources, freshness_days,
                   timeout_s, status, created_at, batch_id, stage, campaign_id, target_lead_id, playbook)
                   VALUES (?,?,?,?,?,?,?,?, 'queued', ?, ?, 'queued', ?, ?, ?)""",
                (tid, req.objective, req.engine, req.provider, req.profile_scope, json.dumps(req.allowed_sources),
                 req.freshness_days, req.timeout_s, db.now(), batch_id, campaign_id, req.target_lead_id, req.playbook))
    db.audit(con, "task", tid, "created", req.model_dump())
    con.commit()
    _cancel[tid] = threading.Event()
    threading.Thread(target=_work, args=(tid,), daemon=True, name=f"task-{tid}").start()
    return db.row(con.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone())


def cancel(con, tid: str) -> bool:
    ev = _cancel.get(tid)
    if not ev:
        return False
    ev.set()
    log(con, tid, "cancellation requested", "warn")
    return True


def _kill_tree(proc: subprocess.Popen):
    if sys.platform == "win32":  # agent CLIs spawn children; kill the whole tree
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
    else:
        proc.kill()


def _finish(con, tid, status, reason=None, stats=None):
    con.execute("UPDATE tasks SET status=?, stage='done', finished_at=?, failure_reason=?, stats=?, pid=NULL "
                "WHERE id=?", (status, db.now(), reason, json.dumps(stats or {}), tid))
    db.audit(con, "task", tid, status, {"reason": reason})
    con.commit()
    log(con, tid, f"task {status}" + (f": {reason}" if reason else ""), "error" if status == "failed" else "info")


def _work(tid: str):
    con = db.connect()
    try:
        _execute(con, tid)
    except Exception as e:  # never leave a task stuck in 'running'
        _finish(con, tid, "failed", f"internal error: {type(e).__name__}: {e}")
    finally:
        _cancel.pop(tid, None)
        con.close()


def _execute(con, tid: str):
    t = db.row(con.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone())
    prov = PROVIDERS[t["provider"]]
    run_dir = RUNS / tid
    run_dir.mkdir(parents=True, exist_ok=True)
    prompt = build_prompt(con, t)
    (run_dir / "prompt.md").write_text(prompt, encoding="utf-8")
    inv = prov.build(prompt, run_dir, t["timeout_s"])
    stdout_p, stderr_p = run_dir / "stdout.txt", run_dir / "stderr.txt"
    flags = subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0
    with open(stdout_p, "wb") as out, open(stderr_p, "wb") as err:
        proc = subprocess.Popen(inv.argv, cwd=run_dir, stdin=subprocess.PIPE if inv.stdin else subprocess.DEVNULL,
                                stdout=out, stderr=err, creationflags=flags)
    started = time.monotonic()
    con.execute("UPDATE tasks SET status='running', started_at=?, pid=?, run_dir=? WHERE id=?",
                (db.now(), proc.pid, str(run_dir), tid))
    con.commit()
    log(con, tid, f"started {prov.name} (pid {proc.pid}) in {run_dir.name}")
    set_stage(con, tid, "searching", "agent is searching sources and reading requirements")
    if inv.stdin:
        proc.stdin.write(inv.stdin.encode("utf-8"))
        proc.stdin.close()

    tail_pos, last_beat, ev, timed_out = 0, started, _cancel[tid], False
    while proc.poll() is None:
        time.sleep(1)
        tail_pos = _tail_progress(con, tid, t["provider"], stdout_p, tail_pos)
        elapsed = time.monotonic() - started
        if ev.is_set():
            _kill_tree(proc)
            return _finish(con, tid, "cancelled", "cancelled by owner")
        if elapsed > t["timeout_s"]:
            # Antigravity can print its finished report and then take seconds to exit: keep a complete result
            _kill_tree(proc)
            timed_out = True
            break
        if time.monotonic() - last_beat >= 30:
            last_beat = time.monotonic()
            log(con, tid, f"process alive, {int(elapsed)}s elapsed")
    _tail_progress(con, tid, t["provider"], stdout_p, tail_pos)

    set_stage(con, tid, "checking", f"agent finished (exit {proc.returncode}); checking its results")
    stdout = stdout_p.read_text(encoding="utf-8", errors="replace")
    stderr = stderr_p.read_text(encoding="utf-8", errors="replace")
    secs = round(time.monotonic() - started)
    try:
        raw, usage = prov.parse(inv, stdout)
        if timed_out:
            if raw is None:
                raise ValueError("no result")
            log(con, tid, f"time limit reached, but the agent had already returned its full report; using it")
    except Exception as e:
        if timed_out:
            return _finish(con, tid, "failed", f"timeout after {t['timeout_s']}s", {"duration_s": secs})
        hint = stderr.strip()[-600:]
        return _finish(con, tid, "failed", f"exit {proc.returncode}; {e}" + (f"; stderr: {hint}" if hint else ""),
                       {"duration_s": secs})
    if raw is None:
        return _finish(con, tid, "failed", f"exit {proc.returncode}; no structured output returned",
                       {"duration_s": secs, "usage": usage})
    (run_dir / "report.json").write_text(json.dumps(raw, indent=2, ensure_ascii=False), encoding="utf-8")
    try:
        report = ResearchReport.model_validate(raw)
    except ValidationError as e:
        return _finish(con, tid, "failed", f"output failed schema validation: {e.error_count()} errors",
                       {"duration_s": secs, "usage": usage})
    if not report.queries_executed and not report.opportunities:
        # The agent answered but did no research (e.g. its web tool failed). That is not a success.
        why = report.access_limitations[0] if report.access_limitations else "agent executed no searches"
        return _finish(con, tid, "failed", f"no research performed: {why}"[:1000],
                       {"duration_s": secs, "usage": usage, "access_limitations": report.access_limitations,
                        "notes": report.notes})
    if t["engine"] == "verification":  # a second opinion on one lead: never ingested as new leads
        set_stage(con, tid, "organising", "comparing the second check with the original report")
        result = verify.apply(con, t, report)
        log(con, tid, f"second AI check: {result['verdict']}: {result['detail']}"[:1000])
        return _finish(con, tid, "succeeded", None, {"duration_s": secs, "usage": usage, **result,
                                                      "queries": report.queries_executed,
                                                      "access_limitations": report.access_limitations})
    for o in report.opportunities:  # Antigravity's search can hand back Google redirect links instead of the page
        if quotecheck.is_redirect_link(o.source_url):
            real = quotecheck.final_url(o.source_url)
            if real:
                o.source_url = real
            else:
                o.missing_information.append("the source link is a Google search redirect that could not be resolved")
    if t["allowed_sources"]:  # the agent may still stray: results from other websites are rejected, not saved
        keep = [o for o in report.opportunities if ingest.on_sites(o.source_url, t["allowed_sources"])]
        report.rejected += [Rejected(source_url=o.source_url, reason="not on the website(s) this search was limited to")
                            for o in report.opportunities if o not in keep]
        report.opportunities = keep
    set_stage(con, tid, "organising", f"{len(report.opportunities)} candidates passed validation; "
                                      "removing duplicates and ranking")
    stats = ingest.ingest_report(con, report, tid, t["provider"], t["freshness_days"])
    stats.update(duration_s=secs, usage=usage, queries=report.queries_executed,
                 sources_searched=report.sources_searched, access_limitations=report.access_limitations,
                 notes=report.notes)
    log(con, tid, f"ingested: {stats['inserted']} new, {stats['updated']} already known, "
                  f"{stats['rejected_by_agent']} rejected by agent, {len(report.access_limitations)} access limitations")
    _finish(con, tid, "succeeded", None, stats)
    try:  # after the task is marked done, so a slow site never holds up the results
        log(con, tid, f"quote check: {quotecheck.check_evidence(con, task_id=tid)}")
    except Exception as e:  # the check is advisory; never fail a finished task over it
        log(con, tid, f"quote check skipped: {type(e).__name__}: {e}", "error")


def _tail_progress(con, tid, provider, path: Path, pos: int) -> int:
    """Surface real progress from Codex's JSONL event stream (other CLIs report only at the end)."""
    if provider != "codex" or not path.exists():
        return pos
    with open(path, "rb") as f:
        f.seek(pos)
        chunk = f.read()
    lines = chunk.split(b"\n")
    for line in lines[:-1]:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        item = e.get("item") or {}
        if e.get("type") == "item.completed" and item.get("type") == "web_search":
            log(con, tid, f"web search: {item.get('query') or item.get('action', '')}"[:300])
    return pos + len(chunk) - len(lines[-1])


def import_report(con, raw: dict, provider: str = "manual", is_mock: bool = False) -> dict:
    """Manual adapter: a report produced elsewhere (e.g. an agent's scheduled task) pasted or uploaded."""
    if raw.get("standard") == "Global Lead Report Standard v1.0":
        report = ingest.from_global_standard_v1(raw)
    else:
        report = ResearchReport.model_validate(raw)
    tid = time.strftime("I%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    con.execute("""INSERT INTO tasks(id, objective, engine, provider, status, created_at, started_at, finished_at)
                   VALUES (?,?,?,?,'succeeded',?,?,?)""",
                (tid, report.notes or "manual import", "import", provider, db.now(), db.now(), db.now()))
    stats = ingest.ingest_report(con, report, tid, provider, is_mock=is_mock)
    con.execute("UPDATE tasks SET stats=? WHERE id=?", (json.dumps(stats), tid))
    log(con, tid, f"imported: {stats}")
    con.commit()
    return {"task_id": tid, **stats}
