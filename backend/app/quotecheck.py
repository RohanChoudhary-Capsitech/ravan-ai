"""Deterministic evidence check: fetch the source page and confirm the agent's quote is really on it.

No AI involved. Results per evidence row:
  match        - the quote's words appear on the page in the same order
  partial      - most of the quote's words are on the page, but not as one exact passage (paraphrase?)
  not_found    - the page loaded but the quote is not there (possible fabrication, or the page changed)
  cannot_check - blocked (403/401/429), scanned or locked PDF, login/JS-only page, timeout, private address, too large
PDFs (tenders, filings) are read with pypdf.
Optional fallback: when a page can't be checked and Agent-Reach (github.com/Panniantong/Agent-Reach) is installed,
its web reader (Jina Reader, which renders JavaScript pages) is asked for the text. It only ever upgrades a
result to match/partial; a block page it returns can never turn into not_found.
"""
import functools
import html
import http.client
import io
import ipaddress
import json
import os
import re
import socket
import subprocess
import urllib.error
import urllib.parse
import urllib.request

from pypdf import PdfReader

from . import db
from .providers import _which

TIMEOUT = 15
MAX_BYTES = 3_000_000
MAX_PDF_BYTES = 15_000_000  # tender documents are often several MB
MAX_PDF_PAGES = 80
MAX_REDIRECTS = 5
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) RAVAN-AI-quote-check/0.3"


class CannotCheck(Exception):
    pass


def safe_url(url: str) -> tuple[str, str]:
    """Percent-encode non-ASCII (₹, accented paths) and refuse anything that is not a public http(s) host.
    Returns the URL and the checked IP address; the download connects to exactly that IP (see _Pinned*)."""
    url = urllib.parse.quote(url.strip(), safe=":/?#[]@!$&'()*+,;=%~")
    p = urllib.parse.urlsplit(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise CannotCheck("not a web address")
    try:
        infos = socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme == "https" else 80))
    except socket.gaierror:
        raise CannotCheck("site address does not resolve")
    ips = [info[4][0].split("%")[0] for info in infos]
    if not ips or not all(ipaddress.ip_address(ip).is_global for ip in ips):
        raise CannotCheck("private or local address refused")
    return url, ips[0]


# DNS-rebinding guard: the socket goes to the IP that safe_url checked, never to a second DNS answer.
# The hostname is still used for the Host header, TLS SNI and certificate checking.
def _pinned(base):
    class Pinned(base):
        def __init__(self, *a, pinned_ip: str, **k):
            super().__init__(*a, **k)
            self._create_connection = lambda addr, *ca, **ck: socket.create_connection((pinned_ip, addr[1]), *ca, **ck)
    return Pinned


_PinnedHTTP, _PinnedHTTPS = _pinned(http.client.HTTPConnection), _pinned(http.client.HTTPSConnection)


class _PinnedHTTPHandler(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(functools.partial(_PinnedHTTP, pinned_ip=req.pinned_ip), req)


class _PinnedHTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(functools.partial(_PinnedHTTPS, pinned_ip=req.pinned_ip), req, context=self._context)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None  # every hop is re-validated by fetch_text


# No proxy: a proxy would resolve the hostname itself and bypass the address check.
_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _PinnedHTTPHandler(), _PinnedHTTPSHandler(),
                                      _NoRedirect)


REDIRECT_HOSTS = ("vertexaisearch.cloud.google.com",)


def is_redirect_link(url: str) -> bool:
    return (urllib.parse.urlsplit(url).hostname or "") in REDIRECT_HOSTS


def final_url(url: str) -> str | None:
    """Where a search-engine redirect link really points. Same safety checks as fetch_text; the body is not read."""
    for _ in range(MAX_REDIRECTS + 1):
        try:
            url, ip = safe_url(url)
        except CannotCheck:
            return None
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        req.pinned_ip = ip
        try:
            _opener.open(req, timeout=TIMEOUT).close()
            return None if is_redirect_link(url) else url
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307, 308) and e.headers.get("Location"):
                url = urllib.parse.urljoin(url, e.headers["Location"])
                if not is_redirect_link(url):
                    return url  # the real page: no need to download it
                continue
            return None if is_redirect_link(url) else url
        except (urllib.error.URLError, TimeoutError, OSError):
            return None
    return None


def fetch_text(url: str) -> str:
    for _ in range(MAX_REDIRECTS + 1):
        url, ip = safe_url(url)
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,text/plain;q=0.9,*/*;q=0.5"})
        req.pinned_ip = ip
        try:
            resp = _opener.open(req, timeout=TIMEOUT)
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307, 308) and e.headers.get("Location"):
                url = urllib.parse.urljoin(url, e.headers["Location"])
                continue
            if e.code in (401, 403, 429, 451, 999):  # 999: LinkedIn's bot block
                raise CannotCheck(f"the site blocks automatic reading (HTTP {e.code})")
            raise CannotCheck(f"page could not be loaded (HTTP {e.code})")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            if "CERTIFICATE" in str(e):
                raise CannotCheck("the site's security certificate could not be verified")
            raise CannotCheck(f"page could not be loaded ({getattr(e, 'reason', e)})")
        with resp:
            ctype = resp.headers.get("Content-Type", "")
            is_pdf = "pdf" in ctype.lower() or url.lower().split("?")[0].endswith(".pdf")
            limit = MAX_PDF_BYTES if is_pdf else MAX_BYTES
            body = resp.read(limit + 1)
        if len(body) > limit:
            raise CannotCheck("document is too large" if is_pdf else "page is too large")
        if is_pdf or body.startswith(b"%PDF-"):
            return pdf_text(body)
        charset = re.search(r"charset=([\w-]+)", ctype)
        return page_text(body.decode(charset.group(1) if charset else "utf-8", errors="replace"))
    raise CannotCheck("too many redirects")


def reader_text(url: str) -> str | None:
    """Page text from Agent-Reach's web reader, or None. Sends the public URL to Jina's reader service."""
    exe = os.environ.get("RAVAN_AGENT_REACH_EXE") or _which("agent-reach")
    if not exe:
        return None
    try:
        safe_url(url)  # never hand a private or local address to another tool
        p = subprocess.run([exe, "web", "read", url], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=90)
        d = json.loads(p.stdout)
    except (CannotCheck, OSError, subprocess.TimeoutExpired, ValueError):
        return None
    return " ".join(i.get("text") or "" for i in d.get("items", [])) if d.get("ok") else None


def pdf_text(data: bytes) -> str:
    """Text of the first MAX_PDF_PAGES pages. Untrusted input: any parser failure is 'cannot check'."""
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(""):  # many PDFs are 'encrypted' with an empty password
            raise CannotCheck("this PDF is password-protected")
        text = "\n".join((page.extract_text() or "") for page in reader.pages[:MAX_PDF_PAGES])
    except CannotCheck:
        raise
    except Exception as e:
        raise CannotCheck(f"this PDF could not be read ({type(e).__name__})")
    if len(text.split()) < 30:
        raise CannotCheck("this PDF has no readable text (probably a scanned image)")
    return text


def page_text(raw: str) -> str:
    raw = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", raw)
    raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    return html.unescape(raw)


def _tokens(s: str) -> list[str]:
    s = s.lower().replace("’", "'").replace("‘", "'")
    return re.findall(r"[\w']+", s)


def compare(quote: str, text: str) -> tuple[str, str]:
    q = [t for t in _tokens(quote.replace("…", " ").replace("...", " "))]
    if len(q) < 3:
        return "cannot_check", "quote is too short to check"
    page = _tokens(text)
    if len(page) < 30:
        return "cannot_check", "page has almost no readable text (needs a login or JavaScript)"
    # an agent's '...' joins fragments, so check each fragment separately
    frags = [f for f in (_tokens(p) for p in re.split(r"…|\.\.\.", quote)) if len(f) >= 3]
    joined = " " + " ".join(page) + " "
    if frags and all(" " + " ".join(f) + " " in joined for f in frags):
        return "match", "quote found word for word on the page"
    present = set(page)
    share = sum(t in present for t in q) / len(q)
    if share >= 0.8:
        return "partial", f"{round(share * 100)}% of the quote's words are on the page, not as one exact passage"
    return "not_found", f"only {round(share * 100)}% of the quote's words are on the page"


def check_evidence(con, ev_ids: list[int] | None = None, lead_id: int | None = None, task_id: str | None = None) -> dict:
    sql = ("SELECT id, source_url, quote, (SELECT missing_info LIKE '%verbatim source quote%' FROM leads "
           "WHERE leads.id=evidence.lead_id) AS is_summary FROM evidence WHERE 1=1")
    args: list = []
    if ev_ids is not None:
        sql += f" AND id IN ({','.join('?' * len(ev_ids)) or 'NULL'})"; args += ev_ids
    if lead_id is not None:
        sql += " AND lead_id=?"; args.append(lead_id)
    if task_id is not None:
        # every lead the search found, including already-known ones whose evidence row belongs to an older task
        sql += " AND lead_id IN (SELECT lead_id FROM lead_tasks WHERE task_id=?)"; args.append(task_id)
    rows = con.execute(sql, args).fetchall()
    con.commit()  # end the read before the slow downloads
    # Download and compare first, write after: a write transaction held across a slow download blocked other
    # searches from saving ("database is locked").
    results: list[tuple[str, str, str, int]] = []
    pages: dict[str, str | CannotCheck] = {}  # one fetch per URL
    read: dict[str, str | None] = {}  # Agent-Reach fallback, one per URL
    for ev in rows:
        url = ev["source_url"]
        if ev["is_summary"]:  # legacy imports (from_global_standard_v1) store a summary, never the exact words
            status, detail = "cannot_check", "this imported report stores a summary, not the client's exact words"
        else:
            if url not in pages:
                try:
                    pages[url] = fetch_text(url)
                except CannotCheck as e:
                    pages[url] = e
            page = pages[url]
            status, detail = ("cannot_check", str(page)) if isinstance(page, CannotCheck) else compare(ev["quote"], page)
            if status == "cannot_check":
                if url not in read:
                    read[url] = reader_text(url)
                if read[url]:
                    s2, d2 = compare(ev["quote"], read[url])
                    if s2 in ("match", "partial"):
                        status, detail = s2, d2 + " (page read with Agent-Reach)"
        results.append((status, detail, db.now(), ev["id"]))
    con.executemany("UPDATE evidence SET check_status=?, check_detail=?, checked_at=? WHERE id=?", results)
    con.commit()
    counts: dict[str, int] = {}
    for status, *_ in results:
        counts[status] = counts.get(status, 0) + 1
    return counts
