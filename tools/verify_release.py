#!/usr/bin/env python3
"""Verify a committed DUNE candidate and archive its publication parent outside the checkout."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
FIXED = set(""".nojekyll CNAME 404.html app.js catalogue.js quote-state.js
indexnow-key.txt llms.txt robots.txt sitemap.xml legal.css mail.css quote-list.css
seo.css styles.css""".split())
KEEP = (".nojekyll", "CNAME", "indexnow-key.txt")
ASSET = re.compile(r"assets/[a-z0-9-]+\.(?:svg|png|webp|jpg)|documents/sinopec/[a-z0-9-]+-(?:en|fr)\.pdf")
HTML = re.compile(r"(?:[a-z0-9-]+/)*index\.html|(?:privacy|terms)(?:-fr)?\.html")


def require(condition, problem):
    if not condition:
        raise SystemExit(problem)


def git(*args):
    return subprocess.check_output(("git", *args), cwd=ROOT)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def tree(ref):
    result = {}
    for record in git("ls-tree", "-rz", ref).split(b"\0"):
        if not record:
            continue
        meta, path = record.decode().split("\t", 1)
        mode, kind, oid = meta.split()
        require(mode == "100644" and kind == "blob", f"Review file type or mode: {path}")
        result[path] = oid
    return result


def public_names(source):
    routes = json.loads((ROOT / "site/routes.json").read_text())
    pages = {r["file"] for r in routes}
    require(len(pages) == len(routes) and all(HTML.fullmatch(p) for p in pages), "Review route inventory")
    return FIXED | pages | {p for p in source if ASSET.fullmatch(p)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", required=True, help="Exact SHA of the current gh-pages tip")
    parser.add_argument("--out", type=Path, required=True, help="New private directory outside this checkout")
    args = parser.parse_args()
    out = args.out.resolve()
    require(out != ROOT and ROOT not in out.parents and not out.exists(), "Choose a new external directory")
    parent = git("rev-parse", "refs/remotes/origin/gh-pages").decode().strip()
    require(parent == args.parent, "Refresh and review the publication parent")
    head = git("rev-parse", "HEAD").decode().strip()
    require(not git("status", "--porcelain", "--untracked-files=no"), "Commit or review tracked changes first")
    source, old = tree(head), tree(parent)
    names = public_names(source)
    require(names <= source.keys(), f"Missing public files: {sorted(names - source.keys())}")
    require(old.keys() == names, f"Review added/removed public paths separately: {sorted(names ^ old.keys())}")
    require(all(source[p] == old[p] for p in KEEP), "Review domain, Pages control or verification changes")
    require((ROOT / "CNAME").read_text().strip() == "energydune.com", "Unexpected custom domain")
    require(not (ROOT / ".nojekyll").read_bytes(), "Unexpected Pages marker")
    for tool, *flags in [("build_site.py", "--check"), ("check_seo.py",)]:
        subprocess.run([sys.executable, "-E", "-B", f"tools/{tool}", *flags],
                       cwd=ROOT, check=True)
    for name in sorted(names):
        if name.endswith(".js"):
            subprocess.run(["node", "--check", name], cwd=ROOT, check=True)
    changed = [p for p in sorted(names) if source[p] != old[p]]
    out.mkdir(mode=0o700, parents=True)
    archive = out / f"gh-pages-{parent}.zip"
    subprocess.run(["git", "archive", "--format=zip", "-o", str(archive), parent], cwd=ROOT, check=True)
    candidate = {}
    with zipfile.ZipFile(archive) as saved:
        require({p for p in saved.namelist() if not p.endswith("/")} == names, "Backup path mismatch")
        for name in sorted(names):
            require(saved.read(name) == git("cat-file", "blob", old[name]), f"Backup mismatch: {name}")
            data = git("cat-file", "blob", source[name])
            require(data == (ROOT / name).read_bytes(), f"Checkout mismatch: {name}")
            candidate[name] = sha(data)
    metadata = {"source": head, "parent": parent, "backup": archive.name,
                "backup_sha256": sha(archive.read_bytes()), "changes": changed}
    (out / "release.json").write_text(json.dumps(metadata, indent=2) + "\n")
    (out / "published-sha256.json").write_text(json.dumps(candidate, indent=2) + "\n")
    (out / "deploy.paths").write_text("".join(p + "\n" for p in changed))
    print(f"Verified {len(candidate)} files, {len(changed)} changed. Review {out / 'release.json'} before publishing.")


if __name__ == "__main__":
    main()
