import json
import uuid
from pathlib import Path

import pytest

from app import campaign_report, campaigns, main, providers
from app.schemas import REPORT_JSON_SCHEMA, Opportunity
from tests.test_api import client, wait  # noqa: F401  (fixture)
from tests.test_business import TeamFake
from tests.test_merge import opp, report

MOBILE = "Mobile Gaming Clients"


@pytest.fixture(scope="module", autouse=True)
def fresh_seed(client):
    """Other test modules delete every saved search in the shared test database; start from a fresh seed."""
    main.con.execute("DELETE FROM campaigns WHERE collection=?", (MOBILE,))
    main.con.execute("DELETE FROM settings WHERE key=?", ("seeded:" + MOBILE,))
    main.con.commit()
    campaigns.seed(main.con)


def mobile_opp(url, company, **kw):
    return opp(url, company, platform="both", genre="Puzzle", engine="Unity", project_size="small", **kw)


def test_schema_asks_for_game_facts_and_never_requires_guessing():
    props = REPORT_JSON_SCHEMA["properties"]["opportunities"]["items"]
    for f in ("platform", "genre", "engine", "project_size"):
        assert f in props["required"]
    assert "unknown" in props["properties"]["platform"]["enum"]
    o = Opportunity(opportunity_type="ACTIVE_REQUIREMENT", title="t", source_url="u", platform="Android")
    assert o.platform == "android" and o.project_size == "unknown" and o.engine is None


def test_game_facts_are_stored_and_filterable(client):
    tag = uuid.uuid4().hex[:6]
    client.post("/api/import", json=report(
        mobile_opp(f"https://m.example/{tag}/1", f"Puzzler {tag}", budget_text="USD 3000"),
        opp(f"https://m.example/{tag}/2", f"Droid {tag}", platform="android", engine="Godot", project_size="large"),
        opp(f"https://m.example/{tag}/3", f"Desk {tag}", platform="other")))
    names = lambda **f: {l["company"] for l in client.get("/api/leads", params={"q": tag, **f}).json()}
    assert names(platform="android") == {f"Puzzler {tag}", f"Droid {tag}"}   # "both" counts as Android
    assert names(platform="ios") == {f"Puzzler {tag}"}
    assert names(engine="unity") == {f"Puzzler {tag}"}                       # case-insensitive
    assert names(project_size="large") == {f"Droid {tag}"}
    assert names(budget="stated") == {f"Puzzler {tag}"}
    lead = client.get("/api/leads", params={"q": f"Puzzler {tag}"}).json()[0]
    assert (lead["platform"], lead["genre"], lead["engine"]) == ("both", "Puzzle", "Unity")
    f = client.get("/api/leads/facets").json()
    assert "Unity" in f["engine"] and "Godot" in f["engine"] and "unknown" not in f["platform"]
    draft = client.get(f"/api/leads/{lead['id']}/draft").json()["text"]
    assert "Unity Puzzle game for Android and iOS" in draft


def test_mobile_campaign_is_seeded_once_and_deletion_is_respected(client):
    mine = sorted((c for c in client.get("/api/campaigns").json() if c["collection"] == MOBILE), key=lambda c: c["id"])
    assert [c["name"] for c in mine] == ["Find Mobile Game Clients Now", "Find Mobile Game Studios",
                                         "Find Publishing Partnerships", "Find Mobile Game Porting Projects",
                                         "Find Future Mobile Gaming Opportunities"]
    assert all(c["playbook"] == "mobile_gaming" and c["every_days"] == 0 and c["next_run_at"] is None for c in mine)
    assert {c["engine"] for c in mine} == {"client_hunter", "lead_generator", "opportunity_radar"}
    client.delete(f"/api/campaigns/{mine[2]['id']}")
    campaigns.seed(main.con)  # as on the next start
    assert len([c for c in client.get("/api/campaigns").json() if c["collection"] == MOBILE]) == 4


def test_campaign_search_uses_the_playbook_and_rev_share_setting(client, monkeypatch):
    providers.PROVIDERS["fake"] = TeamFake("ok")
    monkeypatch.setattr(main, "_research_team", lambda requested=None: ["fake"])
    c = next(c for c in client.get("/api/campaigns").json() if c["name"] == "Find Mobile Game Clients Now")
    run = client.post(f"/api/campaigns/{c['id']}/run").json()
    t = wait(client, run["tasks"][0]["id"])
    assert t["playbook"] == "mobile_gaming"
    prompt = (Path(t["run_dir"]) / "prompt.md").read_text(encoding="utf-8")
    assert "Campaign playbook: Mobile Gaming Clients" in prompt and "looking for Unity mobile game developer" in prompt
    assert "Unpaid and revenue-share-only projects" in prompt and "{rev_share_rule}" not in prompt
    # the brief allows Upwork (just not only Upwork); the playbook must override the general exclusion
    assert "Upwork IS allowed in this campaign" in prompt and prompt.index("Upwork IS allowed") > prompt.index("and Upwork.")
    # the setting changes the rule; a partial settings update keeps the others
    client.put("/api/settings", json={"work_mode": "agency"})
    client.put("/api/settings", json={"allow_rev_share": True})
    s = client.get("/api/settings").json()
    assert s["allow_rev_share"] is True and s["work_mode"] == "agency"  # the earlier setting was kept
    run = client.post(f"/api/campaigns/{c['id']}/run").json()
    t = wait(client, run["tasks"][0]["id"])
    assert "revenue share only, no guaranteed payment" in (Path(t["run_dir"]) / "prompt.md").read_text(encoding="utf-8")
    client.put("/api/settings", json={"allow_rev_share": False, "work_mode": "both"})
    leads = client.get("/api/leads", params={"campaign": c["id"]}).json()
    assert leads and all(l["title"].startswith("TEST FIXTURE") for l in leads)


def test_unknown_playbook_is_refused(client):
    r = client.post("/api/tasks", json={"objective": "x y z", "provider": "fake", "playbook": "nope"})
    assert r.status_code == 400
    r = client.post("/api/tasks", json={"objective": "x y z", "provider": "fake", "playbook": "../_common"})
    assert r.status_code == 422


def test_campaign_report(client):
    r = client.get("/api/campaigns/report.md", params={"collection": MOBILE})
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    md = r.text
    for section in ("## Searches", "## Results against the research targets", "## Needs services now",
                    "## Source coverage", "## Rejected candidates", "## Possible duplicates",
                    "## Recommended actions", "## Limitations"):
        assert section in md
    assert "| 10 |" in md and "TEST FIXTURE" in md
    assert client.get("/api/campaigns/report.md", params={"collection": "nope"}).status_code == 404
