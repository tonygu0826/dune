"""Assemble a static-only, noindex test bundle from an exact GitHub public tree.

Run inside a clone with the pinned gh-pages commit available. The output
directory must be new. Do not attach this bundle to a production domain.
"""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

PUBLIC = "c6ac578a3ac23a993708c1f2e316c9717c3a4914"
WORKER_PREFIX = "energydune-static-check-"
GUARDS = """/*
  X-Robots-Tag: noindex, nofollow, noarchive
  Content-Security-Policy: connect-src 'none'; form-action 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'
  Referrer-Policy: no-referrer
  X-Frame-Options: DENY
  X-Content-Type-Options: nosniff
  Permissions-Policy: camera=(), microphone=(), geolocation=()
  Cache-Control: no-store

/mail*
  Content-Security-Policy: form-action 'none'

/fr/mail*
  Content-Security-Policy: form-action 'none'
"""


def git(*args):
    return subprocess.check_output(["git", *args])


def build(out, name):
    if not re.fullmatch(WORKER_PREFIX + "[a-z0-9-]{5,32}", name):
        raise ValueError("Use a dedicated preview name")
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    files = out / "assets"
    files.mkdir()
    paths = {}
    rules = []
    for row in git("ls-tree", "-r", "-z", PUBLIC).split(b"\0"):
        if not row:
            continue
        meta, path = row.decode().split("\t", 1)
        if not meta.startswith("100644 blob "):
            raise ValueError(path)
        if path in {".nojekyll", "CNAME"}:
            continue
        if not re.fullmatch(
            r"[A-Za-z0-9_/-]+\.(?:css|html|jpg|js|json|pdf|svg|txt|webp|xml)", path
        ) or path.startswith(("api/", "functions/", "_worker", "/")):
            raise ValueError(path)
        data = git("cat-file", "blob", meta.split()[2])
        if path == "robots.txt":
            data = b"User-agent: *\nDisallow: /\n"
        target = files / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        paths[path] = hashlib.sha256(data).hexdigest()
        if target.name == "index.html":
            public_dir = "/" + path[: -len("index.html")]
            if public_dir != "/":
                rules.append(f"{public_dir[:-1]} {public_dir} 301")
            rules.append(f"{public_dir} /{path} 200")
    if len(paths) != 143 or len(rules) != 119:
        raise ValueError("Review unexpected public inventory")
    (files / "_headers").write_text(GUARDS)
    (files / "_redirects").write_text("\n".join(rules) + "\n")
    config = {
        "name": name,
        "compatibility_date": "2026-12-25",
        "workers_dev": True,
        "preview_urls": False,
        "assets": {
            "directory": "./assets",
            "html_handling": "none",
            "not_found_handling": "404-page",
        },
    }
    (out / "wrangler.json").write_text(json.dumps(config, indent=2) + "\n")
    (out / "checksums.json").write_text(
        json.dumps(paths, sort_keys=True, indent=2) + "\n"
    )
    print(f"{name}: {len(paths)} static files, {len(rules)} directory rules")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--name", required=True)
    args = parser.parse_args()
    build(args.output, args.name)
