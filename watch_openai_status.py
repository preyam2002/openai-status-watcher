#!/usr/bin/env python3
import html, re, sys, time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

URL = "https://status.openai.com/history.atom"
ATOM = "{http://www.w3.org/2005/Atom}"
UA = "bolna-status-watcher/0.1"
SLEEP_S = 30


def arg(name):
    v = None
    for i, a in enumerate(sys.argv[:-1]):
        if a == name:
            v = sys.argv[i + 1]
    return v


def fetch(url, etag=None, lm=None):
    h = {"User-Agent": UA}
    if etag:
        h["If-None-Match"] = etag
    if lm:
        h["If-Modified-Since"] = lm
    try:
        with urlopen(Request(url, headers=h), timeout=15) as r:
            return (
                getattr(r, "status", 200),
                r.read(),
                r.headers.get("ETag") or etag,
                r.headers.get("Last-Modified") or lm,
            )
    except HTTPError as e:
        if e.code == 304:
            return 304, None, etag, lm
        raise


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", " ", s or ""))).strip()


def comps(summary_html: str):
    seen, out = set(), []
    for c in re.findall(r"<li>\s*([^<]+?)\s*\(", summary_html or "", flags=re.I):
        c = c.strip()
        if c and c not in seen:
            seen.add(c)
            out.append(c)
    return out


def entries(body: bytes):
    root = ET.fromstring(body)
    out = []
    for e in root.findall(f"{ATOM}entry"):
        out.append(
            (
                (e.findtext(f"{ATOM}id") or "").strip(),
                (e.findtext(f"{ATOM}updated") or "").strip(),
                (e.findtext(f"{ATOM}title") or "").strip(),
                e.findtext(f"{ATOM}summary") or "",
            )
        )
    return out  # newest-first


def emit(updated, title, summary_html):
    ts = (updated or "").replace("T", " ").replace("Z", "Z")
    product = ", ".join(comps(summary_html)) or (title or "OpenAI Status")
    msg = clean(summary_html) or title or "Update"
    print(f"[{ts}] Product: {product}\nStatus: {msg}\n", flush=True)


def main():
    replay = "--replay" in sys.argv
    verbose = "--verbose" in sys.argv
    try:
        limit = int(arg("--limit") or 10)
    except Exception:
        limit = 10
    url = arg("--url") or URL
    try:
        sleep_s = int(arg("--interval") or SLEEP_S)
    except Exception:
        sleep_s = SLEEP_S

    etag = lm = None
    seen = set()
    first = True

    while True:
        try:
            code, body, etag, lm = fetch(url, etag, lm)
            if verbose:
                print(f"checked {url} -> {code}", file=sys.stderr)
            if code == 304 or not body:
                if replay:
                    return
                time.sleep(sleep_s)
                continue

            es = entries(body)
            if replay:
                for _, updated, title, summary in es[: max(0, limit)]:
                    emit(updated, title, summary)
                return

            keys = {(eid, updated) for eid, updated, _, _ in es}
            if first:
                seen = keys
                first = False
                time.sleep(sleep_s)
                continue

            for eid, updated, title, summary in reversed(es):
                if (eid, updated) not in seen:
                    emit(updated, title, summary)
            seen = keys  # bound memory to feed size
            time.sleep(sleep_s)

        except KeyboardInterrupt:
            return
        except Exception as e:
            print(f"watcher warning: {type(e).__name__}: {e}", file=sys.stderr, flush=True)
            time.sleep(60)


if __name__ == "__main__":
    main()
