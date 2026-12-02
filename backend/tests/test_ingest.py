import json
from datetime import date
from pathlib import Path

import pytest

from app import db, ingest
from app.schemas import Opportunity, ResearchReport

TODAY = date(2026, 12, 2)
RESEARCH = Path(__file__).resolve().parents[2] / "docs" / "research" / "COMMUNITY_LEADS.json"
# Real prospect data stays on the owner's PC (git-ignored), so a fresh clone skips the tests that read it.
needs_research = pytest.mark.skipif(not RESEARCH.exists(), reason="docs/research/COMMUNITY_LEADS.json is private and not in git")


def opp(**kw):
    base = dict(opportunity_type="ACTIVE_REQUIREMENT", title="Need Unity dev", company="Acme Games",
                source_url="https://example.com/post/1", evidence_quote="We are hiring a paid Unity contractor",
                paid_evidence="paid contract", publication_date="2026-11-25", buying_intent="high",
                personal_fit="high", agency_fit="medium", contact_channels=["forum DM"])
    base.update(kw)
    return Opportunity(**base)


@pytest.fixture
def con(tmp_path):
    c = db.connect(tmp_path / "t.db")
    db.init(c)
    yield c
    c.close()


@pytest.mark.parametrize("a,b", [
    ("https://www.Example.com/x/?utm_source=a&b=1#frag", "https://example.com/x?b=1"),
    ("https://discussions.unity.com/t/some-title/1724062", "https://discussions.unity.com/t/1724062"),
    ("at://did:plc:abc/app.bsky.feed.post/3mx", "bsky:did:plc:abc/3mx"),
])
def test_canonical_url(a, b):
    assert ingest.canonical_url(a) == ingest.canonical_url(b)


def test_good_lead_scores_and_partial_verification():
    a = ingest.assess(opp(), TODAY)
    assert a["score"] > 60 and a["verification_status"] == "PARTIALLY_VERIFIED"
    assert a["fulfillment"] == "BOTH" and "gates" not in a["score_breakdown"]


@pytest.mark.parametrize("kw,gate", [
    (dict(deadline="2026-11-01"), "deadline passed"),
    (dict(evidence_quote=""), "no supporting evidence"),
    (dict(description="rev share only", paid_evidence=None), "unpaid work"),
    (dict(publication_date="2026-01-01"), "older than 60 days"),
])
def test_hard_gates_cap_score_even_with_high_model_judgement(kw, gate):
    a = ingest.assess(opp(**kw), TODAY)
    assert gate in a["red_flags"] and a["score"] <= 20


def test_never_auto_verified():
    assert ingest.assess(opp(), TODAY)["verification_status"] != "VERIFIED"


def test_import_is_idempotent_and_keeps_evidence(con):
    r = ResearchReport(opportunities=[opp()])
    s1 = ingest.ingest_report(con, r, "t1", "claude", today=TODAY)
    s2 = ingest.ingest_report(con, r, "t1", "claude", today=TODAY)
    assert (s1["inserted"], s2["inserted"], s2["updated"]) == (1, 0, 1)
    assert con.execute("SELECT COUNT(*) FROM leads").fetchone()[0] == 1
    assert con.execute("SELECT COUNT(*) FROM evidence").fetchone()[0] == 1
    # Same opportunity from another agent via a tracking URL: merged, attribution and evidence preserved
    r2 = ResearchReport(opportunities=[opp(source_url="https://www.example.com/post/1/?utm_campaign=x",
                                           evidence_quote="different quote")])
    ingest.ingest_report(con, r2, "t2", "codex", today=TODAY)
    lead = db.row(con.execute("SELECT * FROM leads").fetchone())
    assert lead["agents"] == ["claude", "codex"]
    assert con.execute("SELECT COUNT(*) FROM evidence").fetchone()[0] == 2


def test_cross_source_duplicate_is_candidate_not_merge(con):
    ingest.ingest_report(con, ResearchReport(opportunities=[opp()]), "t", "claude", today=TODAY)
    s = ingest.ingest_report(con, ResearchReport(opportunities=[opp(source_url="https://other.site/acme",
                                                                    company="ACME Games Ltd")]), "t", "codex",
                             today=TODAY)
    assert s["inserted"] == 1 and s["duplicate_candidates"] == 1
    assert con.execute("SELECT COUNT(*) FROM leads").fetchone()[0] == 2


@needs_research
def test_legacy_global_standard_import(con):
    doc = json.loads(RESEARCH.read_text(encoding="utf-8"))
    rep = ingest.from_global_standard_v1(doc)
    assert len(rep.opportunities) == 3 and len(rep.rejected) == 8
    assert rep.opportunities[0].buying_intent == "medium"  # WARM
    # "approx 2026-11-18 (...)" must still parse; "Not disclosed" must become None
    assert rep.opportunities[2].publication_date and rep.opportunities[0].country is None
    s = ingest.ingest_report(con, rep, None, "manual", today=TODAY)
    assert s["inserted"] == 3
    assert ingest.ingest_report(con, rep, None, "manual", today=TODAY)["inserted"] == 0


def test_rejects_wrong_standard():
    with pytest.raises(ValueError):
        ingest.from_global_standard_v1({"standard": "something else"})
