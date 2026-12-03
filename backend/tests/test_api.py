import json
import sys
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import main, providers
from app.providers import Invocation, ResearchProvider

FAKE = str(Path(__file__).with_name("fake_agent.py"))


class FakeProvider(ResearchProvider):
    id, name = "fake", "Fake (tests only)"

    def __init__(self, mode):
        self.mode = mode

    def executable(self):
        return sys.executable

    def get_capabilities(self):
        return providers.Capabilities(True, "no", True)

    def build(self, prompt, run_dir, timeout_s):
        return Invocation([sys.executable, FAKE, self.mode], prompt, run_dir / "stdout.txt")

    def parse(self, inv, stdout):
        return json.loads(stdout), {}


@pytest.fixture(scope="module")
def client():
    with TestClient(main.app) as c:
        yield c


def run(client, mode, **kw):
    providers.PROVIDERS["fake"] = FakeProvider(mode)
    r = client.post("/api/tasks", json={"objective": "find things", "provider": "fake", **kw})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def wait(client, tid, until=("succeeded", "failed", "cancelled"), secs=30):
    for _ in range(secs * 4):
        t = client.get(f"/api/tasks/{tid}").json()
        if t["status"] in until:
            return t
        time.sleep(0.25)
    raise AssertionError(f"task stuck in {t['status']}")


def test_untrusted_host_rejected(client):
    assert client.get("/api/health", headers={"host": "evil.example"}).status_code == 400


def test_profile_roundtrip(client):
    r = client.put("/api/profiles/personal", json={"services": ["Unity development"], "min_budget": ""})
    assert r.json()["data"]["services"] == ["Unity development"]
    assert client.get("/api/profiles/nope").status_code == 404


def test_task_success_flow(client):
    tid = run(client, "ok")
    t = wait(client, tid)
    assert t["status"] == "succeeded", t["failure_reason"]
    assert t["stats"]["inserted"] == 1 and t["stats"]["access_limitations"] == ["reddit blocked"]
    assert t["rejections"][0]["reason"] == "unpaid"
    prompt = (Path(t["run_dir"]) / "prompt.md").read_text(encoding="utf-8")
    assert "Unity development" in prompt and "{objective}" not in prompt
    leads = client.get("/api/leads").json()
    lead = client.get(f"/api/leads/{leads[0]['id']}").json()
    assert lead["evidence"][0]["quote"] == "fixture quote" and lead["agents"] == ["fake"]
    # SSE stream replays real events and closes on the final state
    body = client.get(f"/api/tasks/{tid}/stream").text
    assert "started" in body and "event: done" in body


def test_cancel_kills_process(client):
    tid = run(client, "slow")
    wait(client, tid, until=("running",))
    assert client.post(f"/api/tasks/{tid}/cancel").status_code == 200
    assert wait(client, tid)["status"] == "cancelled"


def test_garbage_output_fails_honestly(client):
    t = wait(client, run(client, "garbage"))
    assert t["status"] == "failed" and "exit 1" in t["failure_reason"]


def test_run_without_research_is_not_success(client):
    t = wait(client, run(client, "noresearch"))
    assert t["status"] == "failed" and "web tool failed to start" in t["failure_reason"]


def test_lead_review_actions(client):
    lid = client.get("/api/leads").json()[0]["id"]
    assert client.patch(f"/api/leads/{lid}", json={"score_override": 90}).status_code == 422
    r = client.patch(f"/api/leads/{lid}", json={"sales_stage": "SHORTLISTED", "score_override": 90,
                                               "override_reason": "known client"}).json()
    assert r["sales_stage"] == "SHORTLISTED" and r["history"][0]["action"] == "updated_by_owner"
    assert client.post(f"/api/leads/{lid}/notes", json={"text": "call Monday"}).json()["notes"][0]["text"]


RESEARCH = Path(__file__).resolve().parents[2] / "docs/research/COMMUNITY_LEADS.json"


@pytest.mark.skipif(not RESEARCH.exists(), reason="docs/research/COMMUNITY_LEADS.json is private and not in git")
def test_import_endpoint_and_mock_isolation(client):
    doc = json.loads(RESEARCH.read_text("utf-8"))
    r = client.post("/api/import", json=doc).json()
    assert r["inserted"] == 3
    assert client.post("/api/import", json=doc).json()["inserted"] == 0
    assert client.post("/api/import", json={"opportunities": [{"bad": 1}]}).status_code == 422
    ov = client.get("/api/overview").json()
    assert ov["leads_total"] == 4 and ov["by_type"]["ACTIVE_REQUIREMENT"] == 4


def test_unknown_provider_rejected(client):
    assert client.post("/api/tasks", json={"objective": "abc", "provider": "nope"}).status_code == 400


def test_antigravity_reads_the_response_field():
    """agy 1.5.x prints {"status":"SUCCESS","response":"<text>"}; the report JSON is inside that text."""
    from app.providers import AntigravityProvider
    out, meta = AntigravityProvider().parse(None, json.dumps(
        {"status": "SUCCESS", "response": 'Here it is:\n{"a": 1}\n', "num_turns": 2}))
    assert out == {"a": 1} and meta == {"status": "SUCCESS", "num_turns": 2}


def test_add_a_client_from_a_pasted_link(client):
    url = "https://www.linkedin.com/posts/founder_looking-for-unity-dev-activity-123"
    text = "Looking for a Unity developer to build our casual mobile game\nBudget $8k, Android and iOS, start next month."
    r = client.post("/api/leads/from-link", json={"url": url, "text": text})
    assert r.status_code == 201 and r.json()["already_known"] is False
    lead = client.get(f"/api/leads/{r.json()['lead_id']}").json()
    assert lead["title"] == "Looking for a Unity developer to build our casual mobile game"
    assert lead["agents"] == ["you"] and lead["source_platform"] == "linkedin.com"
    assert lead["verification_status"] == "UNVERIFIED"  # the owner's paste is never auto-verified
    mail = client.post("/api/leads/from-link", json={"url": url + "-2", "text": text + " Send your portfolio to jobs@example.com."})
    assert client.get(f"/api/leads/{mail.json()['lead_id']}").json()["contact_channels"] == ["jobs@example.com"]
    again = client.post("/api/leads/from-link", json={"url": url + "?utm_source=share", "text": text})
    assert again.json() == {"lead_id": r.json()["lead_id"], "already_known": True}
    assert client.post("/api/leads/from-link", json={"url": "javascript:alert(1)", "text": text}).status_code == 422
    assert client.post("/api/leads/from-link", json={"url": url, "text": "too short"}).status_code == 422


def test_a_paused_agent_never_starts(client, monkeypatch):
    from app import main
    from app.providers import PROVIDERS
    for p in PROVIDERS.values():
        monkeypatch.setattr(p, "executable", lambda: "x")
    monkeypatch.setattr(PROVIDERS["claude"], "get_capabilities", lambda: type("C", (), {"web_research": "yes"})())
    assert "claude" in main._research_team(None)
    assert client.put("/api/settings", json={"paused_agents": ["claude"]}).json()["paused_agents"] == ["claude"]
    try:
        assert "claude" not in main._research_team(None)
        r = client.post("/api/tasks", json={"objective": "find clients", "provider": "claude"})
        assert r.status_code >= 400 and "paused" in r.text
    finally:
        client.put("/api/settings", json={"paused_agents": []})


def test_search_limited_to_websites():
    from app.ingest import on_sites
    from app.schemas import SearchCreate
    import pytest as _pt
    s = SearchCreate(objective="find clients", allowed_sources=["https://www.Reddit.com/r/gameDevClassifieds/", "itch.io"])
    assert s.allowed_sources == ["reddit.com/r/gameDevClassifieds", "itch.io"]
    with _pt.raises(ValueError):
        SearchCreate(objective="find clients", allowed_sources=["Bluesky"])
    sites = s.allowed_sources
    assert on_sites("https://old.reddit.com/r/gamedevclassifieds/comments/1/x", sites)
    assert on_sites("https://itch.io/jobs/123", sites)
    assert not on_sites("https://reddit.com/r/gameDevClassifiedsOther/1", sites)
    assert not on_sites("https://evil-itch.io/jobs", sites) and not on_sites("https://www.upwork.com/jobs/1", sites)



def test_off_site_results_are_rejected(client):
    """The fake agent's only result is on fixture.invalid; a search limited to itch.io must not save it."""
    t = wait(client, run(client, "ok", allowed_sources=["itch.io"]))
    assert t["status"] == "succeeded" and t["stats"]["inserted"] == 0
    assert {"source_url": "https://fixture.invalid/1",
            "reason": "not on the website(s) this search was limited to"} in t["rejections"]
    prompt = (Path(t["run_dir"]) / "prompt.md").read_text(encoding="utf-8")
    assert "ONLY these websites, chosen by the owner: itch.io" in prompt and "site:itch.io" in prompt
    assert client.post("/api/searches", json={"objective": "find", "allowed_sources": ["not a site"]}).status_code == 422


def test_finished_report_is_kept_when_the_agent_is_slow_to_exit(client):
    """Antigravity printed a complete report at 591 s and was still exiting at the 600 s limit: keep the report."""
    from app import runner
    from app.schemas import TaskCreate
    providers.PROVIDERS["fake"] = FakeProvider("late_exit")
    req = TaskCreate.model_construct(objective="find things", engine="client_hunter", provider="fake",
                                     profile_scope="combined", allowed_sources=[], freshness_days=60, timeout_s=3,
                                     target_lead_id=None, playbook=None)
    t = wait(client, runner.create(main.con, req)["id"])
    assert t["status"] == "succeeded", t["failure_reason"]
    assert t["stats"]["inserted"] + t["stats"]["updated"] == 1
    assert any("already returned its full report" in e["message"] for e in t["events"])


def test_google_redirect_links_are_resolved(monkeypatch):
    import urllib.error
    from app import quotecheck
    real = "https://godothire.com/jobs/99/"
    monkeypatch.setattr(quotecheck, "safe_url", lambda u: (u, "8.8.8.8"))

    def fake_open(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 302, "Found", {"Location": real}, None)
    monkeypatch.setattr(quotecheck._opener, "open", fake_open)
    link = "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQabc"
    assert quotecheck.is_redirect_link(link) and not quotecheck.is_redirect_link(real)
    assert quotecheck.final_url(link) == real


def test_antigravity_checks_instead_of_searching(client, monkeypatch):
    """Antigravity is too slow for searches: it is left out of them and picked first for second checks."""
    team = ["claude", "codex", "antigravity"]
    monkeypatch.setattr(main, "_research_team", lambda requested=None: [p for p in team if not requested or p in requested])
    made = []
    monkeypatch.setattr(main.runner, "create", lambda c, req, **kw: made.append(req.provider) or {"id": req.provider})
    client.post("/api/searches", json={"objective": "find clients"})
    assert made == ["claude", "codex"]
    team[:] = ["antigravity"]  # when it is the only researcher it still searches
    made.clear(); client.post("/api/searches", json={"objective": "find clients"})
    assert made == ["antigravity"]
    team[:] = ["claude", "codex", "antigravity"]
    lid = client.get("/api/leads").json()[0]["id"]
    made.clear(); client.post(f"/api/leads/{lid}/reverify")
    assert made == ["antigravity"]
