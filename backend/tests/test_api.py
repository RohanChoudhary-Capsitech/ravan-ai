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
    again = client.post("/api/leads/from-link", json={"url": url + "?utm_source=share", "text": text})
    assert again.json() == {"lead_id": r.json()["lead_id"], "already_known": True}
    assert client.post("/api/leads/from-link", json={"url": "javascript:alert(1)", "text": text}).status_code == 422
    assert client.post("/api/leads/from-link", json={"url": url, "text": "too short"}).status_code == 422
