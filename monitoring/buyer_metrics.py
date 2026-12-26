"""Private, offline comparison of DUNE's 7 and 28 day Search Console windows.

Pass --input DIR --output PRIVATE_DIR [--end YYYY-MM-DD]. For each window
(q7, q7prev, q28, q28prev) save the unfiltered final Web country/query
response or ordered response pages as NAME.json. Supply c* separately for
country totals, a* for generativeAi by country. Do not reconstruct country
totals from queries. OpenSEO may omit default request fields in its response.
"""
import argparse
from datetime import date, datetime, timedelta
import json
import os
from pathlib import Path
import re
from zoneinfo import ZoneInfo

from buyer_focus import LONG_IDS, SHORT_IDS
from google_visibility import COUNTRIES
from sources import SourceError, _aggregate, _number
from strategy_check import load
from visibility import save

PROPERTY = "sc-domain:energydune.com"
PT = ZoneInfo("America/Los_Angeles")
DIMENSIONS = {"q": ["country", "query"], "c": ["country"], "a": ["country"]}


def _read(path, kind, days, today, lookup):
    """Validate the complete export, retaining only planned terms or market totals."""
    with path.open("rb") as f:
        raw = f.read(16_777_217)
    if len(raw) > 16_777_216:
        raise SourceError("file_too_large")
    pages = json.loads(raw)
    if not isinstance(pages, list):
        pages = [pages]
    if not pages or not all(isinstance(p, dict) for p in pages):
        raise SourceError("invalid_input")
    end = date.fromisoformat(pages[0]["endDate"])
    start = end - timedelta(days=days - 1)
    if end >= today:
        raise SourceError("incomplete_dates")
    retained, seen, offset = {}, set(), 0
    for index, p in enumerate(pages):
        if (p.get("ok") is not True or p.get("siteUrl") != PROPERTY
                or p.get("dimensions") != DIMENSIONS[kind]
                or p.get("type", "web") != "web" or p.get("dataState", "final") != "final"
                or p.get("scope", "overall") != ("generativeAi" if kind == "a" else "overall")
                or any(p.get(k) for k in ("filters", "dimensionFilterGroups"))
                or any(p.get(k) is not None for k in ("minPosition", "maxPosition", "minImpressions"))
                or p.get("startDate") != start.isoformat() or p.get("endDate") != end.isoformat()):
            raise SourceError("wrong_scope_or_dates")
        rows = p.get("rows")
        if (not isinstance(rows, list) or p.get("rowCount", len(rows)) != len(rows)
                or p.get("startRow", offset) != offset):
            raise SourceError("invalid_page")
        offset += len(rows)
        more = index + 1 < len(pages)
        if (p.get("hasMore") is not more or (more and not rows)
                or p.get("nextStartRow") != (offset if more else None)):
            raise SourceError("incomplete_pages")
        for r in rows:
            keys = r.get("keys") if isinstance(r, dict) else None
            if (not isinstance(keys, list) or len(keys) != len(DIMENSIONS[kind])
                    or not all(isinstance(k, str) and k for k in keys)):
                raise SourceError("invalid_keys")
            # GSC may supply different case variants, but cannot repeat a key.
            exact = (keys[0].casefold(), *keys[1:])
            if exact in seen:
                raise SourceError("duplicate_row")
            seen.add(exact)
            key = lookup.get(tuple(k.casefold() for k in keys))
            if key is None:
                continue
            if r.get("position") is not None and _number(r["position"]) < 1:
                raise SourceError("invalid_position")
            if kind == "a" and r.get("position") is not None:
                raise SourceError("unexpected_ai_position")
            retained.setdefault(key, []).append(r)
    return end, {key: _aggregate(group) for key, group in retained.items()}


def _terms():
    _, banks = load()
    entries = []
    for row in banks["seo"]:
        key = row["id"]
        brand = re.search(r"\b(dune|sinopec)\b", row["text"], re.I)
        entries.append({"id": key, "query": row["text"], "country": row["market"],
                        "target": row["path"], "language": row["language"],
                        "tail": "short" if key in SHORT_IDS else "long" if key in LONG_IDS else None,
                        "brand": brand[0].upper() if brand else "generic"})
    return entries


def _pair(now, before, comparable=True):
    change = None
    if comparable and now and before:
        change = {"impressions": now["impressions"] - before["impressions"],
                  "clicks": now["clicks"] - before["clicks"],
                  "ctr_pp": None, "position_gain": None}
        if now["ctr"] is not None and before["ctr"] is not None:
            change["ctr_pp"] = 100 * (now["ctr"] - before["ctr"])
        if now["average_position"] and before["average_position"]:
            change["position_gain"] = before["average_position"] - now["average_position"]
    return {"current": now, "previous": before, "change": change}


def _group(items, current, previous):
    """Only compare identically observed sets. An absent row is not a zero."""
    keys = {r["id"] for r in items}
    sets, totals = [], []
    for mapping in (current, previous):
        seen = None if mapping is None else keys.intersection(mapping)
        sets.append(seen)
        totals.append(_aggregate([dict(mapping[k], position=mapping[k]["average_position"])
                                  for k in sorted(seen)]) if seen else None)
    return {"tracked": len(keys), "observed": [len(s) if s is not None else None for s in sets],
            **_pair(*totals, comparable=sets[0] == sets[1])}


def compare(directory, today, end=None):
    entries = _terms()
    focus = [r for r in entries if r["tail"]]
    lookup = {(COUNTRIES[r["country"]], r["query"].casefold()): r["id"] for r in entries}
    lookup.update({(code,): market for market, code in COUNTRIES.items()})
    inputs, issues = {}, {}
    for days in (7, 28):
        for suffix in ("", "prev"):
            for kind in DIMENSIONS:
                key = f"{kind}{days}{suffix}"
                try:
                    inputs[key] = _read(directory / (key + ".json"), kind, days, today, lookup)
                except FileNotFoundError:
                    issues[key] = "missing"
                except SourceError as error:
                    issues[key] = error.code
                except (OSError, KeyError, TypeError, ValueError, OverflowError, RecursionError):
                    issues[key] = "invalid_input"
    if end is None:
        end = next((dt for name, (dt, _) in inputs.items() if not name.endswith("prev")), None)
    if end is not None and end >= today:
        raise ValueError("Expected an elapsed Pacific date")
    result = {"property": PROPERTY, "timezone": PT.key, "issues": issues, "periods": {}}
    for days in (7, 28):
        period = result["periods"][str(days)] = {}
        data = {}
        for label, suffix, ago in (("current", "", 0), ("previous", "prev", days)):
            stop = end - timedelta(days=ago) if end else None
            period[label] = ({"start": (stop - timedelta(days=days - 1)).isoformat(),
                              "end": stop.isoformat()} if stop else None)
            for kind in DIMENSIONS:
                key = f"{kind}{days}{suffix}"
                actual, rows = inputs.get(key, (None, {}))
                if actual != stop and key in inputs:
                    issues[key] = "misaligned_dates"
                data[kind + suffix] = rows if actual and actual == stop else None
        for name, kind in (("web", "c"), ("google_ai", "a")):
            current, previous = data[kind] or {}, data[kind + "prev"] or {}
            period[name] = {c: _pair(current.get(c), previous.get(c)) for c in COUNTRIES}
        now, prev = data["q"], data["qprev"]
        period["queries"] = [{**r, **_pair((now or {}).get(r["id"]), (prev or {}).get(r["id"]))}
                             for r in focus]
        period["groups"] = {}
        for market in COUNTRIES:
            subset = [r for r in entries if r["country"] == market]
            selectors = {label: [r for r in subset if r[field] == label]
                         for field, names in (("tail", ("short", "long")),
                                              ("brand", ("DUNE", "SINOPEC", "generic")))
                         for label in names}
            period["groups"][market] = {k: _group(v, now, prev) for k, v in selectors.items()}
    return result


def _value(r, ai=False, delta=False):
    if r is None:
        return "—"
    sign = "+" if delta else ""
    ctr = r["ctr_pp" if delta else "ctr"]
    rate = "—" if ctr is None else f"{ctr:+.2f}pp" if delta else f"{ctr:.2%}"
    s = f"{r['impressions']:{sign}g} / {r['clicks']:{sign}g} / {rate}"
    if ai:
        return s
    pos = r["position_gain" if delta else "average_position"]
    return s + " / " + ("—" if pos is None else f"{pos:{sign}.2f}")


def render(report):
    lines = ["# DUNE 美加采购搜索对比", "",
             "Google Web 最终数据，太平洋日期。依次为曝光 / 点击 / 点击率 / 平均位置。"
             "点击率变化用百分点，位置变化为前期减本期，正数为提升。Google AI 无排名，不代表推荐或引用。",
             "短尾和长尾只计 21 个重点词，品牌分组覆盖全库 300 词。括号为本期、前期有记录数及目标数。"
             "各组只合计有记录的词，两个时段的词集合相同才计算变化。国家总计单独读取，不能与分组相加。"
             "缺行或未核实用 —，不可视为零。"]
    if report["issues"]:
        lines += ["", "未核实文件 " + "，".join(f"{k}（{v}）" for k, v in report["issues"].items())]
    for days, p in report["periods"].items():
        ranges = [v["start"] + " 至 " + v["end"] if v else "日期未知"
                  for v in (p["current"], p["previous"])]
        lines += ["", f"## {days} 天 · {ranges[0]} 对比 {ranges[1]}", "",
                  "| 市场和关键词 | 本期 | 前期 | 变化 |", "|---|---:|---:|---:|"]
        def line(label, pair, ai=False):
            values = [_value(pair[k], ai, k == "change") for k in ("current", "previous", "change")]
            return "| " + " | ".join([label, *values]) + " |"
        for c in COUNTRIES:
            lines += [line(c + " 网页总计", p["web"][c]), line(c + " Google AI", p["google_ai"][c], True)]
            for name, group in p["groups"][c].items():
                label = {"short": "重点短尾", "long": "重点长尾", "generic": "通用"}.get(name, name)
                a, b = ("—" if n is None else n for n in group["observed"])
                lines.append(line(f"{c} {label}（{a}、{b} / {group['tracked']}）", group))
        for r in p["queries"]:
            tail = "短" if r["tail"] == "short" else "长"
            lines.append(line(f"{r['country']} {tail} [{r['query']}](https://energydune.com{r['target']})", r))
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--end", type=date.fromisoformat, help="Last confirmed final PT date")
    args = parser.parse_args()
    for root in (args.input.resolve(), args.output.resolve()):
        if (os.getenv("GITHUB_ACTIONS") or "daily-report" in root.parts
                or any((p / ".git").exists() for p in (root, *root.parents))):
            parser.error("Run privately outside public workflows and Git checkouts")
    report = compare(args.input, datetime.now(PT).date(), args.end)
    save(args.output, "buyer-metrics.json", json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    save(args.output, "buyer-metrics.md", render(report))


if __name__ == "__main__":
    main()
