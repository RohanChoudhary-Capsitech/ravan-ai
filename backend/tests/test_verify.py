from pathlib import Path

import pytest

from app import main, providers, verify
from app.schemas import Opportunity, ResearchReport
from tests.test_api import client, run, wait  # noqa: F401  (fixture)
from tests.test_business import TeamFake


class Fake2(TeamFake):
    id, name = "fake2", "Second fake (tests only)"


@pytest.fixture
def lead(client, monkeypatch):
    providers.PROVIDERS["fake"] = TeamFake("ok")
    tid = run(client, "ok")
    assert wait(client, tid)["status"] == "succeeded"
    lid = client.get(f"/api/leads?task={tid}").json()[0]["id"]
    monkeypatch.setattr(main, "_research_team", lambda requested=None: ["fake", "fake2"])
    yield client.get(f"/api/leads/{lid}").json()
    providers.PROVIDERS.pop("fake2", None)


def second_check(client, lead, mode):
    providers.PROVIDERS["fake2"] = Fake2(mode)
    r = client.post(f"/api/leads/{lead['id']}/reverify", json={})
    assert r.status_code == 201, r.text
    t = r.json()
    assert t["provider"] == "fake2" and t["engine"] == "verification"  # never the agent that found it
    assert wait(client, t["id"])["status"] == "succeeded"
    return t, client.get(f"/api/leads/{lead['id']}").json()


def test_confirmed_by_second_ai_without_changing_attribution(client, lead):
    n_before = len(client.get("/api/leads").json())
    t, after = second_check(client, lead, "ok")
    assert after["second_check"] == "confirmed" and after["second_check_by"] == "fake2"
    assert "fixture quote" in after["second_check_detail"]
    assert after["agents"] == lead["agents"]                      # verifier did not "find" it
    assert after["verification_status"] != "VERIFIED"              # VERIFIED stays the owner's call
    assert len(client.get("/api/leads").json()) == n_before        # nothing ingested as new
    assert t["id"] not in str(client.get("/api/searches").json())  # not shown as a search
    prompt = (Path(client.get(f"/api/tasks/{t['id']}").json()["run_dir"]) / "prompt.md").read_text(encoding="utf-8")
    assert lead["source_url"] in prompt and "fixture quote" in prompt and "{lead}" not in prompt


def test_disputed_and_inconclusive(client, lead):
    _, after = second_check(client, lead, "dispute")
    assert after["second_check"] == "disputed" and "deadline 2026-10-01 has passed" in after["second_check_detail"]
    _, after = second_check(client, lead, "unsure")
    assert after["second_check"] == "inconclusive" and "403" in after["second_check_detail"]


def test_no_independent_researcher_available(client, lead, monkeypatch):
    monkeypatch.setattr(main, "_research_team", lambda requested=None: ["fake"])
    r = client.post(f"/api/leads/{lead['id']}/reverify", json={})
    assert r.status_code == 409 and "independent" in r.json()["detail"]
    assert client.post("/api/leads/999999/reverify", json={}).status_code == 404


def test_verification_task_needs_a_lead(client):
    r = client.post("/api/tasks", json={"objective": "check", "provider": "fake", "engine": "verification"})
    assert r.status_code == 422


def _opp(**kw):
    base = dict(opportunity_type="ACTIVE_REQUIREMENT", title="t", source_url="https://x.example/a",
                evidence_quote="we need a dev", service="", description="", fit_reason="",
                recommended_next_action="")
    return Opportunity(**{**base, **kw})


def test_verdict_notes_a_different_deadline():
    lead = {"source_url": "https://x.example/a", "deadline": "2026-12-17"}
    status, detail = verify.verdict(lead, ResearchReport(opportunities=[_opp(deadline="2026-12-10")]))
    assert status == "confirmed" and "2026-12-10" in detail
