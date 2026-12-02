import uuid

from tests.test_api import client  # noqa: F401  (fixture)


def opp(url, company, **kw):
    base = {"opportunity_type": "ACTIVE_REQUIREMENT", "title": f"Unity work for {company}", "company": company,
            "buyer": None, "industry": None, "country": None, "website": None, "service": "Unity",
            "description": "d", "budget_text": None, "source_url": url, "source_platform": "test",
            "publication_date": "2026-11-30", "deadline": None, "evidence_quote": f"quote from {url}",
            "paid_evidence": "paid", "buying_intent": "high", "personal_fit": "high", "agency_fit": "low",
            "fit_reason": "f", "signal_explanation": None, "alternative_explanations": None,
            "contact_channels": [], "red_flags": [], "missing_information": [], "recommended_next_action": "n"}
    return {**base, **kw}


def report(*opps):
    return {"opportunities": list(opps), "rejected": [], "queries_executed": ["q"], "sources_searched": [],
            "access_limitations": [], "notes": "merge test"}


def pair(client):
    """Two leads for the same company from different pages -> one open duplicate candidate."""
    tag = uuid.uuid4().hex[:6]
    a, b = f"https://merge.example/{tag}/a", f"https://merge.example/{tag}/b"
    client.post("/api/import", json=report(opp(a, f"Acme {tag}", contact_channels=["email A"])))
    client.post("/api/import", json=report(opp(b, f"Acme {tag}", deadline="2026-12-20", budget_text="USD 5000",
                                                contact_channels=["form B"])))
    leads = {l["source_url"]: l for l in client.get(f"/api/leads?q=Acme {tag}").json()}
    first, second = leads[a], leads[b]
    dup = client.get(f"/api/leads/{second['id']}").json()["duplicates"]
    assert len(dup) == 1
    return first, second, dup[0]["id"], b


def test_merge_moves_everything_to_the_kept_client(client):
    first, second, did, second_url = pair(client)
    client.patch(f"/api/leads/{second['id']}", json={"sales_stage": "CONTACTED"})
    client.post(f"/api/leads/{second['id']}/notes", json={"text": "called them on Monday"})

    r = client.post(f"/api/duplicates/{did}/merged?keep={first['id']}")
    assert r.status_code == 200, r.text
    assert client.get(f"/api/leads/{second['id']}").status_code == 404
    kept = client.get(f"/api/leads/{first['id']}").json()
    assert {e["source_url"] for e in kept["evidence"]} == {first["source_url"], second_url}
    assert [n["text"] for n in kept["notes"]] == ["called them on Monday"]
    assert kept["sales_stage"] == "CONTACTED"                       # owner progress is never lost
    assert kept["deadline"] == "2026-12-20" and kept["budget_text"] == "USD 5000"  # gaps filled
    assert kept["contact_channels"] == ["email A", "form B"]
    assert kept["duplicates"] == []
    assert any(h["action"] == "merged" for h in kept["history"])
    assert [h["action"] for h in kept["history"]].count("created") == 2   # both histories kept


def test_refinding_a_merged_url_updates_the_kept_client(client):
    first, second, did, second_url = pair(client)
    client.post(f"/api/duplicates/{did}/merged")  # default keeps the one found first
    n = len(client.get("/api/leads").json())
    r = client.post("/api/import", json=report(opp(second_url, "Acme again"))).json()
    assert r["inserted"] == 0 and r["updated"] == 1
    assert len(client.get("/api/leads").json()) == n
    assert client.get(f"/api/leads?task={r['task_id']}").json()[0]["id"] == first["id"]


def test_dismiss_and_bad_requests(client):
    first, second, did, _ = pair(client)
    assert client.post(f"/api/duplicates/{did}/merged?keep=999999").status_code == 400
    assert client.post(f"/api/duplicates/{did}/dismissed").json() == {"ok": True}
    assert client.get(f"/api/leads/{second['id']}").json()["duplicates"] == []
    assert client.post(f"/api/duplicates/{did}/merged").status_code == 404   # already resolved
    assert client.post(f"/api/duplicates/{did}/frobnicate").status_code == 400
    assert client.get(f"/api/leads/{first['id']}").status_code == 200        # dismiss deletes nothing
