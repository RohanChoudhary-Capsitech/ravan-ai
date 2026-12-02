"""Deterministic evidence check: fetch the source page and confirm the agent's quote is really on it.

No AI involved. Results per evidence row:
  match        - the quote's words appear on the page in the same order
  partial      - most of the quote's words are on the page, but not as one exact passage (paraphrase?)
  not_found    - the page loaded but the quote is not there (possible fabrication, or the page changed)
  cannot_check - blocked (403/401/429), PDF, login/JS-only page, timeout, private address, too large
"""
import html
import ipaddress
import re
import socket
import urllib.error
import urllib.parse
import urllib.request

from . import db

TIMEOUT = 15
MAX_BYTES = 3_000_000
MAX_REDIRECTS = 5
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) RAVAN-AI-quote-check/0.3"


class CannotCheck(Exception):
    pass


def safe_url(url: str) -> str:
    """Percent-encode non-ASCII (₹, accented paths) and refuse anything that is not a public http(s) host."""
    url = urllib.parse.quote(url.strip(), safe=":/?#[]@!$&'()*+,;=%~")
    p = urllib.parse.urlsplit(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise CannotCheck("not a web address")
    try:
        infos = socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme == "https" else 80))
    except socket.gaierror:
        raise CannotCheck("site address does not resolve")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if not ip.is_global:
            raise CannotCheck("private or local address refused")
    # shortcut: DNS is resolved again by urllib (rebinding window); acceptable for a loopback-only
    # single-user tool fetching public pages. Pin the IP if this ever runs as a shared service.
    return url


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None  # every hop is re-validated by fetch_text


_opener = urllib.request.build_opener(_NoRedirect)


def fetch_text(url: str) -> str:
    for _ in range(MAX_REDIRECTS + 1):
        url = safe_url(url)
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,text/plain;q=0.9,*/*;q=0.5"})
        try:
            resp = _opener.open(req, timeout=TIMEOUT)
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307, 308) and e.headers.get("Location"):
                url = urllib.parse.urljoin(url, e.headers["Location"])
                continue
            if e.code in (401, 403, 429, 451):
                raise CannotCheck(f"the site blocks automatic reading (HTTP {e.code})")
            raise CannotCheck(f"page could not be loaded (HTTP {e.code})")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            if "CERTIFICATE" in str(e):
                raise CannotCheck("the site's security certificate could not be verified")
            raise CannotCheck(f"page could not be loaded ({getattr(e, 'reason', e)})")
        with resp:
            ctype = resp.headers.get("Content-Type", "")
            if "pdf" in ctype or url.lower().split("?")[0].endswith(".pdf"):
                # shortcut: no PDF text extraction (would need a dependency); add pypdf if tenders matter
                raise CannotCheck("PDF documents are not checked automatically yet")
            body = resp.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise CannotCheck("page is too large")
        charset = re.search(r"charset=([\w-]+)", ctype)
        return page_text(body.decode(charset.group(1) if charset else "utf-8", errors="replace"))
    raise CannotCheck("too many redirects")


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
    counts: dict[str, int] = {}
    pages: dict[str, str | CannotCheck] = {}  # one fetch per URL
    for ev in con.execute(sql, args).fetchall():
        url = ev["source_url"]
        if ev["is_summary"]:  # legacy imports (from_global_standard_v1) store a summary, never the exact words
            status, detail = "cannot_check", "this imported report stores a summary, not the client's exact words"
            con.execute("UPDATE evidence SET check_status=?, check_detail=?, checked_at=? WHERE id=?",
                        (status, detail, db.now(), ev["id"]))
            counts[status] = counts.get(status, 0) + 1
            continue
        if url not in pages:
            try:
                pages[url] = fetch_text(url)
            except CannotCheck as e:
                pages[url] = e
        page = pages[url]
        status, detail = ("cannot_check", str(page)) if isinstance(page, CannotCheck) else compare(ev["quote"], page)
        con.execute("UPDATE evidence SET check_status=?, check_detail=?, checked_at=? WHERE id=?",
                    (status, detail, db.now(), ev["id"]))
        counts[status] = counts.get(status, 0) + 1
    con.commit()
    return counts
