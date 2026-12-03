"""Stand-in CLI for tests only. Mode via argv: ok | slow | garbage."""
import json, sys, time
mode = sys.argv[1]
sys.stdin.read()
late_exit = mode == "late_exit"  # prints a full report, then hangs (Antigravity can take a while to exit)
if late_exit:
    mode = "ok"
if mode == "slow":
    time.sleep(60)
if mode == "noresearch":
    print(json.dumps({"opportunities": [], "rejected": [], "queries_executed": [], "sources_searched": [],
                      "access_limitations": ["web tool failed to start"], "notes": ""})); sys.exit(0)
if mode == "dispute":  # verification: the second AI rejects the lead
    print(json.dumps({"opportunities": [], "rejected": [{"source_url": "https://fixture.invalid/1",
                      "reason": "deadline 2026-10-01 has passed"}], "queries_executed": ["opened source"],
                      "sources_searched": ["s"], "access_limitations": [], "notes": ""})); sys.exit(0)
if mode == "unsure":  # verification: could not reach the source
    print(json.dumps({"opportunities": [], "rejected": [], "queries_executed": ["opened source"],
                      "sources_searched": [], "access_limitations": ["fixture.invalid returned 403"], "notes": ""}))
    sys.exit(0)
if mode == "garbage":
    print("not json at all"); sys.exit(1)
print(json.dumps({"opportunities": [{
    "opportunity_type": "ACTIVE_REQUIREMENT", "title": "TEST FIXTURE - not real", "company": "Fixture Co",
    "buyer": None, "industry": None, "country": None, "website": None, "service": "Unity", "description": "fixture",
    "budget_text": None, "source_url": "https://fixture.invalid/1", "source_platform": "test",
    "publication_date": "2026-11-30", "deadline": None, "evidence_quote": "fixture quote", "paid_evidence": "paid",
    "buying_intent": "high", "personal_fit": "high", "agency_fit": "low", "fit_reason": "fixture",
    "signal_explanation": None, "alternative_explanations": None, "contact_channels": [], "red_flags": [],
    "missing_information": [], "recommended_next_action": "none"}],
    "rejected": [{"source_url": "https://fixture.invalid/2", "reason": "unpaid"}],
    "queries_executed": ["q"], "sources_searched": ["s"], "access_limitations": ["reddit blocked"], "notes": ""}))
if late_exit:
    sys.stdout.flush()
    time.sleep(120)
