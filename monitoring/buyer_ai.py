"""Offline DUNE AI comparison, using already collected answers only.

runs.json maps run IDs to {"country": "CA", "language": "fr"} etc. For each
ID save ID.results.json and ID.sources.json with the OpenSEO .data objects
(or ordered page arrays), branded=all, sources by URL and ownership=own/all.
Optional recommendations.json maps observation IDs to booleans from human
review of the original answer, never inferred from mentions or citations.
"""
import argparse
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit

from buyer_focus import GEO_IDS
from strategy_check import load
from visibility import TORONTO, save

METRICS = ("recommended", "mentioned", "sourced", "cited")
HOST = "energydune.com"
INVALID = (OSError, ValueError, TypeError, KeyError, OverflowError, RecursionError, AttributeError)


def _read(path):
    with path.open("rb") as f:
        raw = f.read(16_777_217)
    if len(raw) > 16_777_216:
        raise ValueError("Oversized input")
    return json.loads(raw)


def _rows(folder, run, kind):
    pages = _read(folder / f"{run}.{kind}.json")
    if not isinstance(pages, list):
        pages = [pages]
    if not pages:
        raise ValueError("Missing pages")
    rows = []
    for i, page in enumerate(pages):
        filters = page.get("appliedFilters", {})
        if (page["runId"] != run or not isinstance(page["rows"], list)
                or bool(page["nextCursor"]) != (i + 1 < len(pages))
                or page.get("truncated") and not page["nextCursor"]
                or filters.get("branded", "all") != "all" or filters.get("competitorGap")
                or filters.get("ownership", "all") not in ("own", "all")
                or page.get("groupBy", "url") != "url"):
            raise ValueError("Wrong or incomplete run")
        rows.extend(page["rows"])
    if len(rows) < pages[0].get("totalCount", 0):
        raise ValueError("Incomplete run")
    return rows


def _sources(folder, run):
    urls = defaultdict(set)
    for row in _rows(folder, run, "sources"):
        if row["domain"] != HOST:
            continue
        url = urlsplit(row["url"])
        ids = row["observationIds"]
        if (url.scheme not in ("http", "https") or url.netloc != HOST or row.get("truncated")
                or not isinstance(ids, list) or not ids or not all(isinstance(k, str) and k for k in ids)
                or len(set(ids)) < row.get("answerCount", 0)):
            raise ValueError("Incomplete source references")
        for key in ids:
            urls[key].add(url._replace(query="", fragment="").geturl())
    return urls


def _answer(row, run, locale, urls, review):
    country, language = locale["country"], locale["language"]
    key, branded = row["id"], row["branded"]
    when = datetime.fromisoformat(row["collectedAt"])
    if (not isinstance(key, str) or not key or row.get("runId", run) != run
            or country not in ("CA", "US") or language not in ("en", "fr")
            or not re.fullmatch("[a-zA-Z0-9_-]+", row["engine"])
            or not isinstance(branded, bool) or not row["prompt"].strip() or not when.tzinfo):
        raise ValueError("Unverified answer")
    brands = [b for b in row["brands"] if b.get("own") is True and b.get("domain") == HOST]
    if len(brands) != 1 or not all(isinstance(brands[0][k], bool) for k in ("mentioned", "cited")):
        raise ValueError("Unverified brand")
    brand = brands[0]
    # Being named in the question disqualifies an answer from unsolicited recommendations.
    recommendation = None
    if not branded:
        if isinstance(review.get(key), bool):
            recommendation = review[key]
        elif not brand["mentioned"] and not brand["cited"]:
            recommendation = False
    return {"country": country, "language": language, "engine": row["engine"], "branded": branded,
            "prompt": row["prompt"], "date": when.astimezone(TORONTO).date().isoformat(),
            "recommended": recommendation, "mentioned": brand["mentioned"], "cited": brand["cited"],
            "sourced": key in urls if urls is not None else None,
            "urls": sorted(urls.get(key, ())) if urls is not None else None}


def _records(folder, issues):
    try:
        runs = _read(folder / "runs.json")
        if not isinstance(runs, dict) or not runs:
            raise ValueError("No runs")
    except INVALID:
        issues["runs"] += 1
        return []
    review = {}
    if (folder / "recommendations.json").exists():
        try:
            labels = _read(folder / "recommendations.json")
            if not isinstance(labels, dict):
                raise ValueError("Invalid review")
            review = labels
        except INVALID:
            issues["review"] += 1
    records = {}
    for run, locale in runs.items():
        try:
            if not re.fullmatch("[A-Za-z0-9_-]+", run):
                raise ValueError("Invalid ID")
            results = _rows(folder, run, "results")
        except INVALID:
            issues["results"] += 1
            continue
        try:
            urls = _sources(folder, run)
        except INVALID:
            issues["sources"] += 1
            urls = None
        for row in results:
            try:
                if (row.get("answerStatus") != "answered" or row.get("error")
                        or row.get("excludeFromMetrics") or row.get("status", "completed") != "completed"):
                    issues["excluded"] += 1
                    continue
                entry = _answer(row, run, locale, urls, review)
                key = row["id"]
                if key in records and records[key] != entry:
                    issues["conflict"] += 1
                    records[key] = None
                else:
                    records[key] = entry
            except INVALID:
                issues["invalid_answer"] += 1
    return [item for item in records.values() if item is not None]


def _summary(rows):
    if not rows:
        return None
    result = {"answers": len(rows)}
    for name in METRICS:
        if name == "recommended" and rows[0]["branded"]:
            continue
        values = [r[name] for r in rows if r[name] is not None]
        result[name] = {"yes": sum(values), "known": len(values), "unknown": len(rows) - len(values),
                        "rate": sum(values) / len(rows) if len(values) == len(rows) else None}
    return result


def _compare(groups, split):
    result = []
    for (country, language, engine, branded), rows in sorted(groups.items()):
        cur = [r for r in rows if r["date"] >= split]
        prev = [r for r in rows if r["date"] < split]
        current, previous = _summary(cur), _summary(prev)
        delta = {}
        # A change in prompts or in the number of samples per prompt can change the rate.
        if cur and prev and Counter(r["prompt"] for r in cur) == Counter(r["prompt"] for r in prev):
            for field in METRICS:
                if field in current and current[field]["rate"] is not None and previous[field]["rate"] is not None:
                    delta[field] = 100 * (current[field]["rate"] - previous[field]["rate"])
        result.append({"country": country, "language": language, "engine": engine, "branded": branded,
                       "current": current, "previous": previous, "change_pp": delta})
    return result


def compare(folder, end):
    issues = Counter()
    answers = _records(folder, issues)
    by_id = {r["id"]: r for r in load()[1]["geo"]}
    report = {"timezone": TORONTO.key, "issues": issues, "periods": {},
              "evidence": [r for r in answers if (end - timedelta(days=55)).isoformat() <= r["date"] <= end.isoformat()]}
    for days in (7, 28):
        start = (end - timedelta(days=days-1)).isoformat()
        prior = (end - timedelta(days=2*days-1)).isoformat()
        groups = defaultdict(list)
        focus = {key: defaultdict(list) for key in GEO_IDS}
        for item in report["evidence"]:
            if item["date"] < prior:
                continue
            group = tuple(item[k] for k in ("country", "language", "engine", "branded"))
            groups[group].append(item)
            for key in focus:
                q = by_id[key]
                if (not item["branded"] and item["country"] == q["market"] and item["language"] == q["language"]
                        and item["prompt"].strip().casefold() == q["text"].strip().casefold()):
                    focus[key][group].append(item)
        report["periods"][str(days)] = {
            "current": [start, end.isoformat()], "previous": [prior, (end - timedelta(days=days)).isoformat()],
            "groups": _compare(groups, start),
            "questions": [{"id": k, "prompt": by_id[k]["text"], "country": by_id[k]["market"],
                           "language": by_id[k]["language"], "groups": _compare(focus[k], start)} for k in GEO_IDS]}
    return report


def _line(row):
    if not row:
        return "未测"
    parts = []
    for metric in METRICS:
        if metric not in row:
            parts.append("不适用")
            continue
        m = row[metric]
        known = f"{m['yes']}/{m['known']}" if m["known"] else "未核实"
        parts.append(known + (f"（未知 {m['unknown']}）" if m["unknown"] else ""))
    return f"{row['answers']} 答 · " + "、".join(parts)


def render(report):
    lines = ["# DUNE 历史 AI 回答 · 多伦多自然日", "",
             "依次为主动推荐、品牌提及、来源列表和正文引用，按回答去重。分母仅含可核实回答。"
             "指定品牌的提问不计主动推荐。仅相同问题、相同样本量且指标完整时对比百分点。"]
    if report["issues"]:
        lines.append("需核对的输入或排除记录 " + "，".join(f"{k} {v}" for k, v in report["issues"].items()))
    for days, p in report["periods"].items():
        lines += ["", f"## {days} 天 · {' 至 '.join(p['current'])} 对比 {' 至 '.join(p['previous'])}", "",
                  "| 范围 | 市场及平台 | 本期 | 前期 | 变化（百分点） |", "|---|---|---|---|---|"]
        for label, groups in [("全部", p["groups"])] + [(q["id"], q["groups"]) for q in p["questions"]]:
            if not groups:
                lines.append(f"| {label} | — | 未测 | 未测 | — |")
            for g in groups:
                name = " ".join([g["country"], g["language"], g["engine"], "指名" if g["branded"] else "未指名"])
                delta = "、".join(f"{g['change_pp'][k]:+.1f}" if k in g["change_pp"] else "—" for k in METRICS)
                lines.append(f"| {label} | {name} | {_line(g['current'])} | {_line(g['previous'])} | {delta} |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    today = datetime.now(TORONTO).date()
    parser.add_argument("--end", type=date.fromisoformat, default=today - timedelta(days=1))
    args = parser.parse_args()
    if args.end >= today:
        parser.error("Use a completed Toronto date")
    for folder in (args.input.resolve(), args.output.resolve()):
        if (os.getenv("GITHUB_ACTIONS") or "daily-report" in folder.parts
                or any((p / ".git").exists() for p in (folder, *folder.parents))):
            parser.error("Use private directories outside Git and public workflows")
    report = compare(args.input, args.end)
    save(args.output, "buyer-ai.json", json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    save(args.output, "buyer-ai.md", render(report))


if __name__ == "__main__":
    main()
