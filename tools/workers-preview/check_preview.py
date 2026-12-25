"""Read-only DUNE release QA for a dedicated Workers preview or local loopback.
Only GET is permitted. The client never follows redirects, invokes JavaScript,
sends credentials, contacts production, or requests any external link.
"""

import argparse
import base64
import collections
import concurrent.futures
import datetime
import gzip
import hashlib
import http.client
import json
import re
import ssl
import sys
import threading
import time
import zlib
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree as ET

ORIGIN = "https://energydune.com"
LEGAL = {"/privacy.html", "/privacy-fr.html", "/terms.html", "/terms-fr.html"}
SKIP = {"CNAME", ".nojekyll"}
MIME = {
    "html": "text/html",
    "pdf": "application/pdf",
    "css": "text/css",
    "js": "text/javascript application/javascript",
    "xml": "application/xml text/xml",
    "json": "application/json",
    "txt": "text/plain",
    "jpg": "image/jpeg",
    "svg": "image/svg+xml",
    "webp": "image/webp",
}
MISSING = "/dune-preview-missing-page-check/"
NEGATIVE = {
    MISSING,
    "/CNAME",
    "/.nojekyll",
    "/_headers",
    "/api/enquiries",
    "/api/analytics",
    "/api/enquiries/health",
    "/api/analytics/health",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def uri(name):
    return "/" + (name[:-10] if name.split("/")[-1] == "index.html" else name)


class HTML(HTMLParser):
    def __init__(self, data):
        super().__init__()
        self.lang = ""
        self.canon, self.alt, self.meta, self.refs, self.ids = [], {}, {}, [], set()
        self.forms = []
        self.feed(data.decode("utf-8-sig"))
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang", "").split("-")[0]
        if tag == "meta":
            self.meta[a.get("name", a.get("property", ""))] = a.get("content", "")
        if tag == "form":
            self.forms.append(a.get("id"))
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "link" and a.get("rel") == "canonical":
            self.canon.append(a["href"])
        if tag == "link" and a.get("rel") == "alternate" and "hreflang" in a:
            self.alt[a["hreflang"]] = a["href"]
        for key in ("src", "href", "poster", "action"):
            if a.get(key):
                self.refs.append((a[key], a.get("integrity", "")))
        if a.get("srcset"):
            self.refs.extend(
                (p.strip().split()[0], "") for p in a["srcset"].split(",") if p.strip()
            )
        if tag == "meta" and (a.get("property") or a.get("name")) in (
            "og:image",
            "twitter:image",
        ):
            self.refs.append((a.get("content", ""), ""))


def source_qa(site, errors):
    files = {
        p.relative_to(site).as_posix(): p
        for p in site.rglob("*")
        if p.is_file() and ".git" not in p.relative_to(site).parts
    }
    if any(
        p.is_symlink()
        or p.stat().st_size > 25 * 1024 * 1024
        or site.resolve() not in p.resolve().parents
        for p in files.values()
    ):
        raise ValueError("Unsafe local input")
    if (
        len(files) != 145
        or not SKIP.issubset(files)
        or files["CNAME"].read_text().strip() != "energydune.com"
    ):
        errors.append("Expected the 145-file DUNE release with CNAME and .nojekyll")
    assets = {uri(k): v.read_bytes() for k, v in files.items() if k not in SKIP}
    if len(assets) != 143:
        errors.append("Unexpected public asset count or index collision")
    if any(
        not re.fullmatch("/[a-zA-Z0-9_/.-]*", p)
        or p.startswith(("//", "/api/"))
        or ".." in p
        for p in assets
    ):
        raise ValueError("Unexpected path in input")
    pages = {k: HTML(v) for k, v in assets.items() if k.endswith(("/", "html"))}
    dirs = {k for k in pages if k.endswith("/")}
    if len(dirs) != 60 or set(pages) - dirs != LEGAL | {"/404.html"}:
        errors.append("Expected 60 index files, 4 legal pages and 404.html")
    pdfs = {k for k in assets if k.endswith(".pdf")}
    if len(pdfs) != 34:
        errors.append("Expected 34 PDF files")
    for p in pdfs:
        if not (assets[p].startswith(b"%PDF-") and b"%%EOF" in assets[p][-2048:]):
            errors.append("Invalid PDF " + p)
    robots = assets["/robots.txt"].decode("utf8")
    if (
        "Sitemap: " + ORIGIN + "/sitemap.xml" not in robots
        or "Disallow: /api/" not in robots
    ):
        errors.append("Unexpected source robots.txt")
    sitemap = ET.fromstring(assets["/sitemap.xml"])
    sm = {}
    for node in sitemap.findall("{*}url"):
        u = node.findtext("{*}loc")
        sm[u] = {
            a.get("hreflang"): a.get("href")
            for a in node.findall("{*}link")
            if a.get("rel") == "alternate"
        }
    if len(sitemap) != 64 or set(sm) != {ORIGIN + p for p in (dirs | LEGAL)}:
        errors.append("Sitemap URL or count mismatch")
    counts = collections.Counter()
    queries = set()
    for path, doc in pages.items():
        u = ORIGIN + path
        if doc.canon != [u]:
            errors.append("Canonical mismatch " + path)
        if path == "/404.html":
            if "noindex" not in doc.meta.get("robots", ""):
                errors.append("404 must not be indexed")
        else:
            if doc.lang not in ("en", "fr") or doc.alt.get(doc.lang) != u:
                errors.append("Self alternate " + path)
            if set(doc.alt) != {"en", "fr", "x-default"} or doc.alt.get(
                "x-default"
            ) != doc.alt.get("en"):
                errors.append("Alternate language set " + path)
            if sm.get(u) != doc.alt:
                errors.append("Sitemap alternate mismatch " + path)
            for lang in ("en", "fr"):
                dest = pages.get(urlsplit(doc.alt.get(lang, "")).path)
                if not dest or dest.lang != lang or dest.alt != doc.alt:
                    errors.append("Non-reciprocal alternate " + path + " " + lang)
            counts[doc.lang + "_pages"] += 1
        if path in ("/mail/", "/fr/mail/") and (
            "inquiry-form" not in doc.forms
            or doc.meta.get("dune-enquiry-endpoint") != ORIGIN + "/api/enquiries"
        ):
            errors.append("Unexpected form configuration " + path)
        for target, sri in doc.refs:
            parsed = urlsplit(urljoin(u, target))
            if parsed.scheme != "https" or parsed.netloc != "energydune.com":
                counts["external_refs_not_requested"] += 1
                continue
            local = unquote(parsed.path)
            counts["internal_refs"] += 1
            if local not in assets:
                errors.append(f"Broken link {path} -> {target}")
                continue
            if parsed.fragment and local in pages:
                counts["fragment_refs"] += 1
                if unquote(parsed.fragment) not in pages[local].ids:
                    errors.append(f"Missing anchor {path} -> {target}")
            if sri:
                counts["integrity_refs"] += 1
                kind, token = sri.split("-", 1)
                if (
                    kind not in ("sha256", "sha384", "sha512")
                    or base64.b64encode(
                        hashlib.new(kind, assets[local]).digest()
                    ).decode()
                    != token
                ):
                    errors.append(f"Integrity mismatch {path} -> {target}")
            if parsed.query and re.fullmatch("v=[a-zA-Z0-9_-]+", parsed.query):
                queries.add(local + "?" + parsed.query)
    for path, body in assets.items():
        if path.endswith(".css"):
            for match in re.findall(r"url\(\s*['\"]?([^\s)'\"]+)", body.decode()):
                if match.startswith(("data:", "#")):
                    continue
                parsed = urlsplit(urljoin(ORIGIN + path, match))
                if parsed.netloc == "energydune.com":
                    counts["css_refs"] += 1
                    if parsed.path not in assets:
                        errors.append("Broken CSS reference " + path + " -> " + match)
    if (
        b"mode: 'same-origin'" not in assets["/app.js"]
        or b"redirect: 'error'" not in assets["/app.js"]
    ):
        errors.append("Unexpected enquiry transport constraints")
    if b"location.origin !== site" not in assets["/tracking.js"]:
        errors.append("Tracking lacks origin guard")
    counts.update(
        source_files=len(files),
        source_bytes=sum(f.stat().st_size for f in files.values()),
        deployed_files=len(assets),
        deployed_bytes=sum(map(len, assets.values())),
        index_pages=len(dirs),
        legal_pages=len(LEGAL),
        html=len(pages),
        pdf=len(pdfs),
        sitemap_urls=len(sm),
        versioned_assets=len(queries),
    )
    return assets, queries, dict(counts)


def endpoint(raw):
    p = urlsplit(raw)
    local = p.hostname in ("127.0.0.1", "localhost", "::1")
    preview = bool(
        re.fullmatch(r"[a-z0-9-]+\.[a-z0-9-]+\.workers\.dev", p.hostname or "")
    )
    if (
        p.username is not None
        or p.password is not None
        or p.path not in ("", "/")
        or p.query
        or p.fragment
    ):
        raise ValueError("Only a plain preview origin is allowed")
    if local and p.scheme in ("http", "https") and p.port and p.port >= 1024:
        return p
    if not preview or p.scheme != "https" or p.port not in (443, None):
        raise ValueError("Require HTTPS staged Worker or loopback")
    if not p.hostname.startswith("energydune-static-check-"):
        raise ValueError("Only a dedicated DUNE preview is allowed")
    return p


def fetcher(ep):
    # Keep each TCP/TLS connection on its own thread and exact destination.
    tls = ssl.create_default_context()
    current = threading.local()

    def reset():
        old = getattr(current, "conn", None)
        if old:
            old.close()
        current.conn = None

    def get(path):
        if not re.fullmatch(
            r"/[a-zA-Z0-9_/.-]*(?:\?[a-zA-Z0-9_=&.-]+)?", path
        ) or path.startswith("//"):
            raise ValueError("Unexpected request path")
        for n in range(1, 4):
            try:
                if not getattr(current, "conn", None):
                    current.conn = (
                        http.client.HTTPSConnection(
                            ep.hostname, ep.port, context=tls, timeout=8
                        )
                        if ep.scheme == "https"
                        else http.client.HTTPConnection(ep.hostname, ep.port, timeout=8)
                    )
                current.conn.request(
                    "GET",
                    path,
                    headers={
                        "User-Agent": "DUNE-isolated-asset-check/1.0",
                        "Accept-Encoding": "identity",
                        "DNT": "1",
                    },
                )
                r = current.conn.getresponse()
                hdr = {k.lower(): r.getheader(k) for k in r.headers}
                body = r.read(1024 * 1024 + 1)
                if len(body) > 1024 * 1024:
                    raise ValueError("Response exceeds 1 MiB safety cap")
                enc = hdr.get("content-encoding", "").strip().lower()
                if enc == "gzip":
                    body = gzip.decompress(body)
                elif enc == "deflate":
                    body = zlib.decompress(body)
                elif enc not in ("identity", ""):
                    raise ValueError("Unexpected transfer encoding " + enc)
                if r.status in (502, 503, 504, 520, 522, 524, 530) and n < 3:
                    reset()
                    time.sleep(0.6 * n)
                    continue
                return r.status, hdr, body, n, ""
            except (OSError, http.client.HTTPException, zlib.error, ValueError) as exc:
                reset()
                if n == 3:
                    return 0, {}, b"", n, str(exc)[:200]
                time.sleep(0.4 * n)

    return get


def check_remote(base, assets, queries, errors, workers, robots):
    get = fetcher(endpoint(base))
    expected = dict(assets)
    if robots:
        body = robots.read_bytes()
        if not re.search(rb"(?im)^Disallow:\s*/\s*$", body) or not re.search(
            rb"(?im)^User-agent:\s*\*\s*$", body
        ):
            raise ValueError("Preview-only robots.txt must deny crawlers")
        expected["/robots.txt"] = body
    targets = (
        sorted(expected)
        + sorted(queries)
        + ["/mail/?category=industrial", "/fr/mail/?category=industrial"]
        + sorted(NEGATIVE)
    )

    def one(path):
        code, h, b, n, error = get(path)
        p = urlsplit(path).path
        row = {"path": path, "status": code, "attempts": n, "bytes": len(b)}
        problems = []
        if error:
            problems.append(error)
        if "location" in h:
            row["location"] = h["location"][:180]
        row["noindex"] = bool(
            re.search(r"\bnoindex\b", h.get("x-robots-tag", ""), re.IGNORECASE)
        )
        if path in NEGATIVE:
            if code not in ((404,) if path == MISSING else (403, 404)):
                problems.append("expected isolated 403/404")
            if path == MISSING:
                row["custom404_match"] = b == assets["/404.html"]
                if not row["custom404_match"]:
                    problems.append("missing custom 404")
        else:
            if code != 200:
                problems.append("expected 200 without redirect")
            row["sha256"] = digest(b)
            row["expected_sha256"] = digest(expected[p])
            row["sha256_match"] = row["sha256"] == row["expected_sha256"]
            if not row["sha256_match"]:
                problems.append("wrong body")
            if not row["noindex"]:
                problems.append("missing preview X-Robots-Tag noindex")
            typ = "html" if p.endswith("/") else p.split(".")[-1]
            row["mime"] = h.get("content-type", "").split(";")[0].strip().lower()
            if row["mime"] not in MIME.get(typ, "").split():
                problems.append("unexpected MIME " + row["mime"])
            if typ == "html":
                policy = h.get("content-security-policy", "")
                row["connect_locked"] = bool(
                    re.search(
                        r"(?:^|[,;])\s*connect-src\s+'none'\s*(?:$|[,;])",
                        policy,
                        re.IGNORECASE,
                    )
                )
                row["form_locked"] = bool(
                    re.search(
                        r"(?:^|[,;])\s*form-action\s+'none'\s*(?:$|[,;])",
                        policy,
                        re.IGNORECASE,
                    )
                )
                row["same_origin_form"] = "form-action 'self'" in policy
                if not row["connect_locked"]:
                    problems.append("preview must block connections")
                if p in ("/mail/", "/fr/mail/") and not row["form_locked"]:
                    problems.append("enquiry pages must block native form submissions")
                if b"data-quote method=" in b and (
                    row["form_locked"] or not row["same_origin_form"]
                ):
                    problems.append("same-origin prefill GET blocked")
        row["problems"] = problems
        return row

    first = one("/")
    if first["status"] != 200:
        errors.append("Preview root inaccessible, other checks not run")
        return [first], {"aborted": True}
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        rows = [first] + list(pool.map(one, targets[1:]))
    for r in rows:
        if r["problems"]:
            errors.append(r["path"] + " : " + ", ".join(r["problems"]))
    main = [r for r in rows if r["path"] in expected]
    summary = {
        "attempts": sum(r["attempts"] for r in rows),
        "targets": len(rows),
        "passed": sum(not r["problems"] for r in rows),
        "source_hash_matches": sum(
            r.get("sha256") == digest(assets[r["path"]]) for r in main
        ),
        "deployment_hash_matches": sum(bool(r.get("sha256_match")) for r in main),
        "noindex_assets": sum(r["noindex"] for r in main),
        "connection_blocked_html": sum(bool(r.get("connect_locked")) for r in main),
        "enquiry_forms_blocked": sum(
            bool(r.get("form_locked"))
            for r in main
            if r["path"] in ("/mail/", "/fr/mail/")
        ),
        "legal_pages_ok": sum(r["path"] in LEGAL and not r["problems"] for r in main),
        "pdf_ok": sum(r["path"].endswith(".pdf") and not r["problems"] for r in main),
        "api_denied": sum(
            r["path"].startswith("/api/") and not r["problems"] for r in rows
        ),
        "directory_pages_ok": sum(
            r["path"].endswith("/") and not r["problems"] for r in main
        ),
        "query_paths_ok": sum("?" in r["path"] and not r["problems"] for r in rows),
    }
    return rows, summary


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path)
    ap.add_argument("preview")
    ap.add_argument("report", type=Path)
    ap.add_argument("--workers", type=int, default=4, choices=range(1, 7))
    ap.add_argument(
        "--local-only",
        action="store_true",
        help="Validate release files locally. No network requests.",
    )
    ap.add_argument(
        "--preview-robots",
        type=Path,
        help="Optional path to an intentionally blocked preview robots.txt",
    )
    args = ap.parse_args()
    if (
        args.report.suffix != ".json"
        or args.report.is_symlink()
        or args.source.resolve() in args.report.resolve().parents
    ):
        ap.error("Report must be a JSON file outside the source tree")
    data = {
        "timestamp": datetime.datetime.now(datetime.UTC).isoformat(),
        "preview": args.preview,
        "local_only": args.local_only,
        "robots_override": bool(args.preview_robots),
        "errors": [],
    }
    assets, queries, data["baseline"] = source_qa(args.source, data["errors"])
    if not args.local_only and not data["errors"]:
        data["requests"], data["remote"] = check_remote(
            args.preview,
            assets,
            queries,
            data["errors"],
            args.workers,
            args.preview_robots,
        )
    data["success"] = not data["errors"]
    args.report.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    summary = {k: v for k, v in data.items() if k not in ("requests", "errors")}
    summary["error_count"] = len(data["errors"])
    summary["first_errors"] = data["errors"][:12]
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if data["success"] else 1


if __name__ == "__main__":
    sys.exit(main())
