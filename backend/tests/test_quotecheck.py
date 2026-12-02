import pytest

from app import quotecheck
from tests.test_api import client, run, wait  # noqa: F401  (fixture)

PAGE = "<html><script>var x='We need a Unity developer'</script><body><p>Hi all! We&#39;re looking for a " \
       "<b>Unity developer</b> to build a mobile prototype. Budget is $5k, paid on delivery.</p>" + \
       "<p>filler words to make the page long enough</p>" * 10 + "</body></html>"


@pytest.mark.parametrize("quote,status", [
    ("We're looking for a Unity developer to build a mobile prototype.", "match"),
    ("looking for a Unity developer … Budget is $5k, paid on delivery", "match"),   # fragments joined by …
    ("Budget is $5k paid on delivery, looking for a Unity developer prototype", "partial"),  # reordered
    ("We will pay 50,000 euros for a console port of our racing game", "not_found"),
    ("Hi", "cannot_check"),
])
def test_compare(quote, status):
    assert quotecheck.compare(quote, quotecheck.page_text(PAGE))[0] == status


def test_script_text_is_not_evidence():
    text = quotecheck.page_text("<script>We need a Unity developer now</script>" + "<p>other words here</p>" * 20)
    assert quotecheck.compare("We need a Unity developer now", text)[0] == "not_found"


def test_login_wall_cannot_check():
    assert quotecheck.compare("We need a Unity developer", "Sign in to continue")[0] == "cannot_check"


@pytest.mark.parametrize("url", ["http://127.0.0.1:8765/api/leads", "http://localhost/", "http://10.0.0.1/",
                                 "http://169.254.169.254/latest/meta-data", "file:///C:/Windows/win.ini",
                                 "ftp://example.com/x"])
def test_private_and_non_web_addresses_refused(url):
    with pytest.raises(quotecheck.CannotCheck):
        quotecheck.safe_url(url)


def test_non_ascii_url_is_encoded(monkeypatch):
    monkeypatch.setattr(quotecheck.socket, "getaddrinfo", lambda *a: [(0, 0, 0, "", ("93.184.216.34", 80))])
    assert quotecheck.safe_url("https://example.com/₹5000-job") == "https://example.com/%E2%82%B95000-job"


def test_search_checks_quotes_and_api_reports_them(client, monkeypatch):
    def fake_fetch(url):
        if "blocked" in url:
            raise quotecheck.CannotCheck("the site blocks automatic reading (HTTP 403)")
        return "ignored"
    monkeypatch.setattr(quotecheck, "fetch_text", fake_fetch)
    monkeypatch.setattr(quotecheck, "compare", lambda q, t: ("match", "quote found word for word on the page"))
    tid = run(client, "ok")
    assert wait(client, tid)["status"] == "succeeded"
    for _ in range(50):  # the check runs right after the task is marked done
        lead = client.get(f"/api/leads?task={tid}").json()[0]
        if lead["quote_checks"]:
            break
        __import__('time').sleep(0.1)
    assert lead["quote_checks"] == "match"
    ev = client.get(f"/api/leads/{lead['id']}").json()["evidence"][0]
    assert ev["check_status"] == "match" and ev["checked_at"]
    assert set(client.post(f"/api/leads/{lead['id']}/check-quotes").json()) == {"match"}
    assert client.post("/api/leads/999999/check-quotes").status_code == 404


def test_legacy_summary_is_not_flagged_as_fabricated(client, monkeypatch):
    monkeypatch.setattr(quotecheck, "fetch_text", lambda url: pytest.fail("summaries must not be fetched"))
    doc = {"standard": "Global Lead Report Standard v1.0", "leads": [{
        "source_url": "https://example.com/legacy-summary-post", "required_service": "Pixel art game",
        "supporting_evidence": "Topic retrieved; 10 replies; later replies point to an email."}]}
    r = client.post("/api/import", json=doc).json()
    lead = client.get(f"/api/leads?task={r['task_id']}").json()[0]
    assert client.post(f"/api/leads/{lead['id']}/check-quotes").json() == {"cannot_check": 1}
    ev = client.get(f"/api/leads/{lead['id']}").json()["evidence"][0]
    assert "summary" in ev["check_detail"]
