from datetime import datetime, timedelta, timezone

import pytest

from app import campaigns, main, providers
from tests.test_api import client, wait  # noqa: F401  (fixture)
from tests.test_business import TeamFake


@pytest.fixture
def team(monkeypatch):
    providers.PROVIDERS["fake"] = TeamFake("ok")
    monkeypatch.setattr(main, "_research_team", lambda requested=None: ["fake"])  # never start real agents


def new(client, **kw):
    body = {"name": "Unity clients", "objective": "find people hiring a Unity developer", **kw}
    r = client.post("/api/campaigns", json=body)
    assert r.status_code == 201, r.text
    return r.json()


def finish(client, c):
    for t in client.get("/api/searches").json():
        if t["id"] == c["last_search_id"]:
            for r in t["researchers"]:
                wait(client, r["task_id"])


def test_save_and_run_now_links_the_search(client, team):
    c = new(client, every_days=1, run_now=True)
    assert c["last_run_at"] and c["running"] and c["last_search_id"]
    finish(client, c)
    s = next(s for s in client.get("/api/searches").json() if s["id"] == c["last_search_id"])
    assert s["campaign"] == "Unity clients"
    # ran just now, so the next run is a day later and it is not due
    nxt = datetime.fromisoformat(client.get("/api/campaigns").json()[0]["next_run_at"])
    assert timedelta(hours=23) < nxt - datetime.now(timezone.utc) <= timedelta(days=1)
    assert c["id"] not in [d["id"] for d in campaigns.due(main.con)]


def test_scheduler_runs_only_due_enabled_idle_campaigns(client, team):
    for c in campaigns.list_all(main.con):
        client.delete(f"/api/campaigns/{c['id']}")
    daily = new(client, name="daily", every_days=1)            # never run -> due now
    manual = new(client, name="manual", every_days=0)          # never scheduled
    paused = new(client, name="paused", every_days=1)
    client.patch(f"/api/campaigns/{paused['id']}", json={"enabled": False})
    assert {c["name"] for c in campaigns.due(main.con)} == {"daily"}
    started = campaigns.run_due(main.con, main._team_search)
    assert len(started) == 1
    # while its search runs it is never started twice
    assert campaigns.run_due(main.con, main._team_search) == []
    assert client.post(f"/api/campaigns/{daily['id']}/run").status_code in (201, 409)
    assert manual["next_run_at"] is None


def test_missed_runs_catch_up_once(client, team):
    c = new(client, name="weekly", every_days=7)
    long_ago = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat(timespec="seconds")
    main.con.execute("UPDATE campaigns SET last_run_at=? WHERE id=?", (long_ago, c["id"]))
    main.con.commit()
    assert [d["id"] for d in campaigns.due(main.con)].count(c["id"]) == 1


def test_edit_validation_and_delete_keeps_results(client, team):
    c = new(client, name="to delete", every_days=1, run_now=True)
    finish(client, c)
    assert client.patch(f"/api/campaigns/{c['id']}", json={"every_days": 99}).status_code == 422
    assert client.patch(f"/api/campaigns/{c['id']}", json={"every_days": 7}).json()["every_days"] == 7
    assert client.post("/api/campaigns", json={"name": "", "objective": "x"}).status_code == 422
    assert client.delete(f"/api/campaigns/{c['id']}").status_code == 204
    assert client.get(f"/api/leads?task={c['last_search_id']}").json()  # clients it found are kept
    assert client.post(f"/api/campaigns/{c['id']}/run").status_code == 404


def test_failed_scheduled_run_is_recorded_not_raised(client, monkeypatch):
    monkeypatch.setattr(main, "_research_team", lambda requested=None: [])
    c = new(client, name="no agents", every_days=1)
    campaigns.run_due(main.con, main._team_search)  # must not raise
    hist = main.con.execute("SELECT action FROM audit WHERE entity='campaign' AND entity_id=?", (str(c["id"]),)).fetchall()
    assert "run_failed" in [h[0] for h in hist]
    client.delete(f"/api/campaigns/{c['id']}")
