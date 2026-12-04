import uuid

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
    assert quotecheck.safe_url("https://example.com/₹5000-job") == ("https://example.com/%E2%82%B95000-job", "93.184.216.34")


def test_any_private_answer_refuses_the_host(monkeypatch):
    # a host that returns one public and one private address is refused outright
    monkeypatch.setattr(quotecheck.socket, "getaddrinfo",
                        lambda *a: [(0, 0, 0, "", ("93.184.216.34", 80)), (0, 0, 0, "", ("10.0.0.5", 80))])
    with pytest.raises(quotecheck.CannotCheck, match="private"):
        quotecheck.safe_url("http://mixed.example/")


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


# ---- PDFs (tenders, filings) ----
def make_pdf(lines: list[str]) -> bytes:
    """A minimal real PDF with one page of Helvetica text; offsets in the xref table are computed."""
    ops = "BT /F1 11 Tf 14 TL 50 780 Td " + " ".join(f"({l}) Tj T*" for l in lines) + " ET"
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Contents 4 0 R "
            "/Resources << /Font << /F1 5 0 R >> >> >>",
            f"<< /Length {len(ops)} >>\nstream\n{ops}\nendstream",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    return out + f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()


TENDER = ["The Authority intends to procure game development services",
          "for the production of digital training modules.", "Deadline for tenders: 17 December 2026."] + \
         [f"Section {i}: general conditions apply to all suppliers and lots." for i in range(6)]


def test_pdf_quote_is_found():
    text = quotecheck.pdf_text(make_pdf(TENDER))
    assert quotecheck.compare("intends to procure game development services for the production of digital training",
                              text)[0] == "match"
    assert quotecheck.compare("We pay 2 million euros for a racing game port to consoles", text)[0] == "not_found"


@pytest.mark.parametrize("data,reason", [
    (make_pdf([]), "no readable text"),                       # e.g. a scanned image
    (b"%PDF-1.4\nthis is not really a pdf", "could not be read"),
])
def test_unreadable_pdfs_cannot_be_checked(data, reason):
    with pytest.raises(quotecheck.CannotCheck, match=reason):
        quotecheck.pdf_text(data)


def test_password_protected_pdf():
    from pypdf import PdfReader, PdfWriter
    import io
    w = PdfWriter()
    w.append(PdfReader(io.BytesIO(make_pdf(TENDER))))
    w.encrypt("secret")
    buf = io.BytesIO()
    w.write(buf)
    with pytest.raises(quotecheck.CannotCheck, match="password"):
        quotecheck.pdf_text(buf.getvalue())


def test_fetch_detects_pdf_by_content_type(monkeypatch):
    """Full fetch path against a local server (the public-address guard is bypassed for this test only)."""
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer
    body = make_pdf(TENDER)

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "application/pdf")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setattr(quotecheck, "safe_url", lambda u: (u, "127.0.0.1"))
    try:
        text = quotecheck.fetch_text(f"http://127.0.0.1:{srv.server_port}/notice?id=1")  # no .pdf in the URL
    finally:
        srv.shutdown()
    assert "digital training modules" in text


def test_download_connects_to_the_checked_ip_not_a_second_dns_answer(monkeypatch):
    """DNS-rebinding guard. 'rebind.invalid' never resolves, so the page can only load if the socket goes to the
    IP that safe_url approved (here a local test server); the Host header must still name the site."""
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer
    seen = {}

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            seen["host"] = self.headers["Host"]
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(PAGE.encode())

        def log_message(self, *a):
            pass
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://rebind.invalid:{srv.server_port}/post"
    monkeypatch.setattr(quotecheck, "safe_url", lambda u: (u, "127.0.0.1"))
    try:
        text = quotecheck.fetch_text(url)
    finally:
        srv.shutdown()
    assert "Unity developer" in text
    assert seen["host"] == f"rebind.invalid:{srv.server_port}"


def test_slow_pages_never_block_other_searches_from_saving(client, monkeypatch):
    """Regression: the checker used to hold the database write lock while downloading the next page, so a search
    finishing at the same time failed with 'database is locked'."""
    import sqlite3
    import threading
    import time
    from app import db
    from tests.test_merge import opp, report
    tag = uuid.uuid4().hex[:6]
    r = client.post("/api/import", json=report(opp(f"https://slow.example/{tag}/1", f"Slow A {tag}"),
                                               opp(f"https://slow.example/{tag}/2", f"Slow B {tag}"))).json()
    ids = [x[0] for x in db.connect().execute("SELECT id FROM evidence WHERE task_id=?", (r["task_id"],))]
    assert len(ids) == 2

    def slow_fetch(url):
        time.sleep(1.5)  # a slow website
        return "ignored"
    monkeypatch.setattr(quotecheck, "fetch_text", slow_fetch)
    monkeypatch.setattr(quotecheck, "compare", lambda q, t: ("match", "found"))
    checker = threading.Thread(target=lambda: quotecheck.check_evidence(db.connect(), ev_ids=ids))
    checker.start()
    time.sleep(2.0)  # the checker is now downloading the second page
    other = sqlite3.connect(db.DB_PATH, timeout=0.5)  # another search saving its results
    try:
        other.execute("INSERT INTO settings(key, value) VALUES ('lock-probe', '1') "
                      "ON CONFLICT(key) DO UPDATE SET value='1'")
        other.commit()
    finally:
        other.close()
        checker.join()
    rows = db.connect().execute(f"SELECT check_status FROM evidence WHERE id IN ({ids[0]},{ids[1]})").fetchall()
    assert [x[0] for x in rows] == ["match", "match"]


def test_agent_reach_reads_pages_that_could_not_be_checked(client, monkeypatch):
    """A JS-only/blocked page is re-read with Agent-Reach; its text may upgrade the result, never downgrade it."""
    from app import main
    monkeypatch.setattr(quotecheck, "fetch_text", lambda url: (_ for _ in ()).throw(quotecheck.CannotCheck("JS page")))
    monkeypatch.setattr(quotecheck, "compare", lambda q, t: {"READER": ("match", "found"), "BLOCK": ("not_found", "no")}[t])
    tid = run(client, "ok"); wait(client, tid)
    lid = client.get(f"/api/leads?task={tid}").json()[0]["id"]
    monkeypatch.setattr(quotecheck, "reader_text", lambda url: "READER")
    assert quotecheck.check_evidence(main.con, lead_id=lid) == {"match": 1}
    assert "Agent-Reach" in client.get(f"/api/leads/{lid}").json()["evidence"][0]["check_detail"]
    monkeypatch.setattr(quotecheck, "reader_text", lambda url: "BLOCK")  # e.g. Reddit's "you've been blocked" page
    assert quotecheck.check_evidence(main.con, lead_id=lid) == {"cannot_check": 1}


def test_reader_text_uses_agent_reach_only_for_public_pages(monkeypatch):
    import subprocess
    monkeypatch.setenv("RAVAN_AGENT_REACH_EXE", "agent-reach")
    out = '{"ok": true, "items": [{"text": "page words"}]}'
    monkeypatch.setattr(quotecheck.subprocess, "run", lambda argv, **kw: subprocess.CompletedProcess(argv, 0, out, ""))
    monkeypatch.setattr(quotecheck, "safe_url", lambda u: (u, "8.8.8.8"))
    assert quotecheck.reader_text("https://jobs.example.com/1") == "page words"
    monkeypatch.setattr(quotecheck, "safe_url", lambda u: (_ for _ in ()).throw(quotecheck.CannotCheck("private")))
    assert quotecheck.reader_text("http://127.0.0.1/admin") is None
