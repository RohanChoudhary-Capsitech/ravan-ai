from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app import business, main, providers
from tests.test_api import FakeProvider, wait


@pytest.mark.parametrize("text,expected", [
    ("Budget: MYR 5600 for up to 2 months.", (5600, "MYR")),
    ("$5k-$10k", (5000, "USD")),
    ("EUR 120,000 excl. VAT", (120000, "EUR")),
    ("€1.000.000", (1000000, "EUR")),
    ("Paid; rate not disclosed", None),
    ("Estimated value", None),
    (None, None),
])
def test_parse_budget_only_explicit_amounts(text, expected):
    assert business.parse_budget(text) == expected


def lead(**kw):
    base = dict(verification_status="PARTIALLY_VERIFIED", sales_stage="DISCOVERED", opportunity_state="UNKNOWN",
                score=70, score_override=None, score_breakdown={}, opportunity_type="ACTIVE_REQUIREMENT",
                budget_text=None)
    base.update(kw)
    return base


def test_priority_respects_gates_and_closed_states():
    assert business.priority(lead()) == "high"
    assert business.priority(lead(score=45)) == "medium"
    assert business.priority(lead(score_breakdown={"gates": ["deadline passed"]})) == "low"
    assert business.priority(lead(opportunity_state="EXPIRED")) == "closed"
    assert business.priority(lead(sales_stage="WON")) == "closed"


def test_known_value_never_guesses():
    v = business.known_value([lead(budget_text="USD 2,000"), lead(budget_text="USD 3,000"),
                              lead(budget_text="not stated"), lead(opportunity_type="EMERGING_SIGNAL",
                                                                   budget_text="USD 9,000,000")])
    assert v == {"by_currency": {"USD": 5000.0}, "with_budget": 2, "budget_unknown": 1}


@pytest.fixture(scope="module")
def client():
    with TestClient(main.app) as c:
        yield c


class TeamFake(FakeProvider):
    def get_capabilities(self):
        return providers.Capabilities(True, "yes", True)


def test_team_search_records_real_stages(client):
    providers.PROVIDERS["fake"] = TeamFake("ok")
    r = client.post("/api/searches", json={"objective": "find clients", "providers": ["fake"]})
    assert r.status_code == 201, r.text
    batch, tid = r.json()["batch_id"], r.json()["tasks"][0]["id"]
    t = wait(client, tid)
    assert t["status"] == "succeeded" and t["stage"] == "done"
    msgs = [e["message"] for e in t["events"]]
    assert any("searching" in m for m in msgs) and any("checking" in m for m in msgs) \
        and any("removing duplicates" in m for m in msgs)
    s = next(s for s in client.get("/api/searches").json() if s["id"] == batch)
    assert s["status"] == "done" and s["researchers"][0]["provider"] == "fake"
    assert s["sources_unavailable"] == ["reddit blocked"]
    assert client.get(f"/api/leads?task={batch}").json()[0]["title"].startswith("TEST FIXTURE")


def test_team_search_unavailable_when_no_agent(client):
    r = client.post("/api/searches", json={"objective": "find clients", "providers": ["does-not-exist"]})
    assert r.status_code == 503 and "temporarily unavailable" in r.json()["detail"]


def test_settings_roundtrip(client):
    assert client.get("/api/settings").json()["onboarded"] is False
    assert client.put("/api/settings", json={"work_mode": "agency", "onboarded": True}).json()["work_mode"] == "agency"


def test_actions_deadline_followup_and_contact(client):
    lid = client.get("/api/leads").json()[0]["id"]
    soon = (date.today() + timedelta(days=3)).isoformat()
    main.con.execute("UPDATE leads SET deadline=? WHERE id=?", (soon, lid))
    main.con.commit()
    kinds = {a["kind"] for a in client.get("/api/actions").json() if a["lead_id"] == lid}
    assert "deadline" in kinds
    client.patch(f"/api/leads/{lid}", json={"sales_stage": "CONTACTED", "follow_up_on": date.today().isoformat()})
    acts = client.get("/api/actions").json()
    assert any(a["kind"] == "follow_up" and a["lead_id"] == lid for a in acts)
    assert client.patch(f"/api/leads/{lid}", json={"follow_up_on": "tomorrow"}).status_code == 422


def test_report_and_csv_have_no_technical_fields(client):
    rep = client.get("/api/report").json()
    assert rep["expenses"]["additional_spend"] == 0 and "by_source" in rep
    csv = client.get("/api/report/clients.csv")
    assert csv.headers["content-type"].startswith("text/csv")
    head = csv.text.splitlines()[0]
    assert "Client" in head and "score" not in head.lower() and "prompt" not in csv.text.lower()


def test_draft_uses_only_profile_facts(client):
    client.put("/api/profiles/agency", json={})  # empty profile -> placeholders, never invented facts
    lid = client.get("/api/leads").json()[0]["id"]
    d = client.get(f"/api/leads/{lid}/draft").json()
    assert "[your name / studio]" in d["text"] and "[link to a relevant project]" in d["text"]
    r = client.patch(f"/api/leads/{lid}", json={"outreach_draft": d["text"]}).json()
    assert r["outreach_draft"] == d["text"]


def test_concurrent_dashboard_requests(client):
    """The dashboard fires several requests at once; a shared connection used to corrupt reads."""
    from concurrent.futures import ThreadPoolExecutor
    urls = ["/api/overview", "/api/actions", "/api/searches", "/api/leads", "/api/report"] * 8
    with ThreadPoolExecutor(8) as ex:
        codes = list(ex.map(lambda u: client.get(u).status_code, urls))
    assert set(codes) == {200}
