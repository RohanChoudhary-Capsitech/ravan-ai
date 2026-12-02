from app import backup, db
from tests.test_api import client  # noqa: F401  (fixture)


def test_backup_and_restore_roundtrip(client):
    client.put("/api/profiles/personal", json={"services": ["Before backup"], "min_budget": ""})
    b = client.post("/api/backups").json()
    assert b["counts"]["profiles"] >= 1 and b["size_bytes"] > 0
    assert b["name"] in [x["name"] for x in client.get("/api/backups").json()]

    client.put("/api/profiles/personal", json={"services": ["After backup"], "min_budget": ""})
    r = client.post(f"/api/backups/{b['name']}/restore").json()
    assert client.get("/api/profiles/personal").json()["data"]["services"] == ["Before backup"]

    # the restore made its own safety backup, so it can be undone
    client.post(f"/api/backups/{r['safety_backup']}/restore")
    assert client.get("/api/profiles/personal").json()["data"]["services"] == ["After backup"]


def test_restore_rejects_bad_names_and_running_search(client):
    for name in ("nope.db", "ravan-20990101-000000.db"):
        assert client.post(f"/api/backups/{name}/restore").status_code == 404
    for name in ("../ravan.db", "..\ravan.db", "ravan-20990101-000000.db/../../x.db"):
        try:
            backup.restore(name, db.connect())
            raise AssertionError("path traversal accepted")
        except backup.RestoreError:
            pass
    b = client.post("/api/backups").json()
    con = db.connect()
    con.execute("INSERT INTO tasks(id, objective, engine, provider, status, created_at) "
                "VALUES ('T-running', 'x', 'client_hunter', 'fake', 'running', ?)", (db.now(),))
    con.commit()
    try:
        assert client.post(f"/api/backups/{b['name']}/restore").status_code == 409
    finally:
        con.execute("DELETE FROM tasks WHERE id='T-running'")
        con.commit()
        con.close()


def test_only_newest_backups_are_kept(client, monkeypatch):
    monkeypatch.setattr(backup, "KEEP", 3)
    names = [backup.create("test")["name"] for _ in range(5)]
    kept = [x["name"] for x in backup.list_all()]
    assert kept == names[::-1][:3]


def test_daily_backup_only_once_a_day(client):
    backup.create("test")
    assert backup.auto_daily() is None
