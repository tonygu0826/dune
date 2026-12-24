"""Read local Git objects only. Never check out or execute code from the observed branches."""
import hashlib
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit

if __package__:
    from . import ai_access
else:
    import ai_access

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "codex/seo-geo-source"
LIVE = "gh-pages"
# The first known good deployment. Compare subsequent snapshots to their predecessor too.
BASE = {
    "main": "9709200d1a5630877bb89c2dd014c12e43af0055",
    SOURCE: "3464b39440861aa0b8be053c2101c0ee65f7171a",
    LIVE: "bbf132e2f6de9b1729a1caefb8f8bd48fc21a9ba",
}
DISCOVERY = {"robots.txt", "sitemap.xml"} | {path[1:] for path in ai_access.FEEDS.values()}
HEX = re.compile("[a-f0-9]{40}")


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=ROOT,
                                   timeout=5, stderr=subprocess.DEVNULL)


def tree(commit):
    files = {}
    for entry in git("ls-tree", "-rzl", commit).split(b"\0"):
        if not entry:
            continue
        fields, path = entry.decode().split("\t", 1)
        mode, kind, oid, size = fields.split()
        if mode == "100644" and kind == "blob" and HEX.fullmatch(oid):
            files[path] = (oid, int(size))
        else:
            files[path] = None
    return files


def ancestry(previous, current):
    if not isinstance(previous, str) or not HEX.fullmatch(previous):
        return None
    if previous == current:
        return True
    try:
        git("merge-base", "--is-ancestor", previous, current)
        return True
    except subprocess.CalledProcessError as exc:
        # Full checkout plus missing previous object means the old tip is no longer reachable.
        return False if exc.returncode in (1, 128) else None


def compare(site, source, live):
    # A source branch may contain more unpublished files. Compare every public path.
    same = sum(bool(info and source.get(name) == info) for name, info in live.items())
    required = {".nojekyll", "CNAME", "404.html", "index.html", "mail/index.html", "fr/mail/index.html"}
    expected = {name for name in live if name.endswith(".html") and name != "404.html"} | DISCOVERY
    measured = {}
    for page in [*site["pages"], *site["resources"].values()]:
        path = urlsplit(page["url"]).path
        name = path.lstrip("/") + ("index.html" if path.endswith("/") else "")
        if page.get("status") == 200 and page.get("sha256"):
            measured[name] = page["sha256"]
    matches = observed = 0
    for name in sorted(expected & measured.keys())[:100 + len(DISCOVERY)]:
        blob = live.get(name)
        if blob and blob[1] <= 1024 * 1024:
            observed += 1
            matches += hashlib.sha256(git("cat-file", "blob", blob[0])).hexdigest() == measured[name]
    missing = len((required | DISCOVERY) - live.keys())
    extra = len(measured.keys() - expected)
    state = "ok"
    if missing or same != len(live) or extra or observed != matches:
        state = "attention"
    elif observed != len(expected) or not site["summary"].get("sitemap_valid"):
        state = "incomplete"
    return {"status": state, "source_ok": same, "published": len(live), "missing_required": missing,
            "live_ok": matches, "live_observed": observed, "live_expected": len(expected), "extra": extra}


def inspect(site, previous):
    try:
        if git("rev-parse", "--is-shallow-repository").strip() != b"false":
            return {"status": "unknown"}
        tips = {name: git("rev-parse", "refs/remotes/origin/" + name).decode().strip() for name in BASE}
        if not all(HEX.fullmatch(v) for v in tips.values()):
            return {"status": "unknown"}
        prior = (previous or {}).get("release_refs")
        prior = prior if isinstance(prior, dict) else {}
        history = {k: ancestry(prior.get(k, BASE[k]), v) for k, v in tips.items()}
        result = compare(site, tree(tips[SOURCE]), tree(tips[LIVE]))
        result["history"] = history
        result["comparison"] = "previous" if prior else "initial"
        if False in history.values():
            result["status"] = "attention"
        elif None in history.values() and result["status"] == "ok":
            result["status"] = "incomplete"
        site["release_refs"] = tips
        return result
    except (subprocess.SubprocessError, OSError, ValueError, KeyError):
        return {"status": "unknown"}


def render(result):
    if not result:
        return []
    if result["status"] == "unknown":
        return ["未能读取仓库版本，发布一致性及分支历史未核实。", ""]
    label = {"ok": "一致", "attention": "需核对", "incomplete": "覆盖不全"}[result["status"]]
    history = result["history"]
    basis = "上次记录" if result["comparison"] == "previous" else "首次核验版本"
    changed = [k for k, v in history.items() if v is False]
    message = (f"发布核对（{label}）　发布文件与源分支相同 {result['source_ok']}/{result['published']}，"
               f"在线页面、robots.txt、sitemap.xml 和五份知识文件匹配发布版 {result['live_ok']}/{result['live_expected']}，"
               f"分支历史延续{basis} {sum(v is True for v in history.values())}/{len(history)}。")
    if result["extra"] or result["missing_required"]:
        message += f" 额外在线路径 {result['extra']}，缺少关键发布文件 {result['missing_required']}。"
    if changed:
        message += " 需核对历史的分支为 " + "、".join(changed) + "。"
    return [message, ""]
