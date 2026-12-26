"""Versioned keyword and prompt coverage using one public crawl, without AI calls."""
import csv
import buyer_focus
from collections import Counter
from datetime import date
import hashlib
import json
from pathlib import Path
import re

from actions import ORIGIN, _normalize, evaluate

ROOT = Path(__file__).resolve().parent
FOLDER = ROOT / "strategy"
CATEGORIES = {
    "seo": {"core": 20, "brand": 30, "product": 80, "application": 40,
            "sourcing": 40, "region": 30, "technical": 40, "comparison": 20},
    "geo": {"supplier": 20, "purchase": 20, "selection": 20, "comparison": 15,
            "application": 15, "trust": 10},
}
FOCUS = ("/lubricants/", "/fr/lubrifiants/", "/products/industrial-lubricants/",
         "/fr/products/lubrifiants-industriels/")
LEGAL = {"/privacy.html", "/privacy-fr.html", "/terms.html", "/terms-fr.html"}


def validate(kind, rows, paths):
    counts = CATEGORIES[kind]
    total = sum(counts.values())
    prefix = "S" if kind == "seo" else "G"
    if (Counter(r["category"] for r in rows) != counts or
            [r["id"] for r in rows] != [f"{prefix}{i:03d}" for i in range(1, total + 1)] or
            len({_normalize(r["text"]) for r in rows}) != total or
            {r["path"] for r in rows} != set(paths) - LEGAL):
        raise ValueError("Check the approved scope, uniqueness, route coverage and IDs")
    for row in rows:
        path = row["path"]
        terms = row["evidence"].split("|")
        if (not re.fullmatch(r"/(?:[a-z0-9-]+/)*", path) or
                row["language"] != ("fr" if path.startswith("/fr/") else "en") or
                row["market"] not in ("US", "CA") or row["priority"] not in ("P1", "P2", "P3") or
                not _normalize(row["text"]) or (kind == "geo" and not row["text"].endswith("?")) or
                not 2 <= len(terms) <= 4 or
                not all(_normalize(t) for term in terms for t in term.split("~"))):
            raise ValueError(f"Review plan data at {row['id']}")


def load():
    lock = json.loads((FOLDER / "scope.json").read_text(encoding="utf-8"))
    paths = lock["paths"]
    if (len(set(paths)) != len(paths) or len(paths) != 64 or
            not set(FOCUS).union(LEGAL).issubset(paths)):
        raise ValueError("Review the approved route inventory")
    for name in ("queries.csv", "strategy/seo.csv", "strategy/geo.csv"):
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != lock["sha256"][name]:
            raise ValueError("The approved keyword or prompt baseline changed")
    banks = {}
    for kind in CATEGORIES:
        with (FOLDER / (kind + ".csv")).open(encoding="utf-8", newline="") as f:
            banks[kind] = list(csv.DictReader(f))
        validate(kind, banks[kind], paths)
    return lock, banks


def inspection_batch(paths, day):
    """Read-only GSC inspection list for the private task. No outbound requests."""
    rest = [p for p in sorted(paths) if p not in FOCUS]
    offset = (day - date(2026, 12, 13)).days * 6 % len(rest)
    return [ORIGIN + p for p in (*FOCUS, *rest[offset:offset+6])]


def missing_terms(groups, normalized_body):
    # Every group needs a whole-token match. Alternatives do not imply suitability.
    return [group for group in groups.split("|")
            if not any(" " + _normalize(term) + " " in normalized_body for term in group.split("~"))]


def assess(site, main_text, day, previous=None):
    lock, banks = load()
    paths = lock["paths"]
    pages = {p["url"]: p for p in site.get("pages", [])}
    full = site.get("summary", {}).get("sitemap_valid") is True and not any(
        i.get("code") == "sitemap-cap" for i in site.get("issues", []))
    planned = {ORIGIN + p for p in paths}
    targets = sorted(set(paths) - LEGAL)
    # All rows for a given canonical path share technical and language checks.
    checks = evaluate(site, [{"candidate_target_path": path,
                              "language": "fr" if path.startswith("/fr/") else "en"}
                             for path in targets])["keyword_tests"]
    probes = {path: check for path, check in zip(targets, checks)}
    bodies = {p: " " + _normalize(main_text.get(ORIGIN + p, "")) + " " for p in targets}
    result = {"plan": lock["plan"], "status": "ok" if full else "partial",
              "missing_pages": sorted(planned - pages.keys()) if full else None,
              "new_pages": sorted(pages.keys() - planned) if full else None,
              "observed_pages": len(pages.keys() & planned),
              "inspection_batch": inspection_batch(paths, day), "technical": {}, "banks": {}}
    if result["missing_pages"] or result["new_pages"]:
        result["status"] = "attention"
    for path, probe in probes.items():
        result["technical"][path] = {
            "status": probe["on_site_status"],
            "exceptions": {c["name"]: c["status"] for c in probe["checks"] if c["status"] != "passed"}}
    comparable = (previous or {}).get("plan") == lock["plan"]
    for kind, rows in banks.items():
        prior = previous.get("banks", {}).get(kind, {}).get("items", {}) if comparable else {}
        items = {}
        counts = Counter()
        for row in rows:
            key, path = row["id"], row["path"]
            tech = probes[path]["on_site_status"]
            misses = None
            if tech == "passed" and bodies[path].strip():
                misses = missing_terms(row["evidence"], bodies[path])
            state = "unknown" if misses is None else ("gap" if misses else "matched")
            counts[tech] += 1
            counts["content_" + state] += 1
            items[key] = {"path": path, "text": row["text"], "priority": row["priority"],
                          "category": row["category"], "market": row["market"], "language": row["language"],
                          "technical": tech, "signal": state, "missing": misses}
        changes = None
        if prior:
            changes = {label: [k for k, v in items.items() if v["signal"] == end and
                               prior.get(k, {}).get("signal") == start]
                       for label, start, end in (("lost", "matched", "gap"), ("gained", "gap", "matched"))}
        result["banks"][kind] = {"total": len(rows), "items": items, "changes": changes,
                                  **{key: counts[key] for key in ("passed", "failed", "unknown",
                                     "content_matched", "content_gap", "content_unknown")}}
        if counts["failed"]:
            result["status"] = "attention"
        elif (counts["unknown"] or counts["content_unknown"]) and result["status"] == "ok":
            result["status"] = "partial"
    result["buyer_focus"] = buyer_focus.summarize(result["banks"])
    return result


def render(report):
    if not report:
        return []
    lines = ["## 第一期词库和问题库", ""]
    if report.get("status") == "unavailable":
        return lines + ["计划或数据文件无法验证，扩展检查未完成。原 20 项和安全检查独立保留。", ""]
    lines += [f"版本 {report['plan']}，已核对站点地图中的 {report['observed_pages']}/64 个计划网址。"
              "60 个业务页承接查询，4 个法律页只核对技术状态。", "",
              "| 对象 | 目标页通过 / 异常 / 未知 | 正文线索齐全 / 缺项 / 未知 |",
              "| --- | --- | --- |"]
    for key, bank in report["banks"].items():
        lines.append(f"| {key.upper()} {bank['total']} | {bank['passed']} / {bank['failed']} / {bank['unknown']} "
                     f"| {bank['content_matched']} / {bank['content_gap']} / {bank['content_unknown']} |")
    lines += ["", "正文按各项预设词组匹配。线索齐全仍需核对语义、适用性和来源。"
              "收录、实际排名及 AI 回答引用由私有数据另行核验。", ""]
    if report["missing_pages"] or report["new_pages"]:
        lines.append(f"- 计划网址缺失 {len(report['missing_pages'])}，新增未分配 {len(report['new_pages'])}，需复核。")
    for key, bank in report["banks"].items():
        gaps = [k for k, v in bank["items"].items() if v["signal"] == "gap" and v["priority"] == "P1"]
        delta = bank["changes"]
        note = (f"新增缺项 {len(delta['lost'])}，补齐 {len(delta['gained'])}" if delta is not None
                else "没有同版本基线")
        lines.append(f"- {key.upper()} {note}。优先复核 {len(gaps)} 项" +
                     (f"（{'、'.join(gaps[:4])} 等）。" if gaps else "。"))
    return lines + ["", "逐项结果、未匹配词组及待查索引网址见 daily-result.json 的 strategy。", ""]
