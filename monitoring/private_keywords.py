"""Local join of the SEO plan with already retrieved OpenSEO Search Console rows.

Use unfiltered Web, dataState=final, dimensions=['country','query'], from offset
zero for each week. OpenSEO may omit request parameters in its response. One
file holds the result object or a list of pages in startRow order. This module
has no client, does not fetch missing pages and only returns planned terms.
"""
import csv
from datetime import date, timedelta
import json
from pathlib import Path
import re

from google_visibility import COUNTRIES, _query_metrics
from sources import GSC_PROPERTIES, SourceError


def read_strategy():
    path = Path(__file__).with_name("strategy") / "seo.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        rows = [{"id": r["id"], "country": r["market"], "query": r["text"],
                 "path": r["path"], "category": r["category"],
                 "brand_term": bool(re.search(r"\b(?:dune|sinopec)\b", r["text"], re.I))}
                for r in csv.DictReader(stream)]
    if (len(rows) != 300 or len({(r["country"], r["query"].casefold()) for r in rows}) != 300
            or any(r["country"] not in COUNTRIES or not r["query"].strip() for r in rows)):
        raise SourceError("invalid_seo_plan")
    return rows


def _week(data, terms, today):
    pages = data if isinstance(data, list) else [data]
    if not pages or any(not isinstance(p, dict) for p in pages):
        raise SourceError("invalid_web_data")
    first = pages[0]
    start = date.fromisoformat(first["startDate"])
    end = date.fromisoformat(first["endDate"])
    if end - start != timedelta(days=6) or end >= today:
        raise SourceError("invalid_web_dates")
    matches = {country: [] for country in COUNTRIES}
    offset = 0
    complete = True
    for i, page in enumerate(pages):
        if (page.get("ok") is not True or page.get("siteUrl") not in GSC_PROPERTIES
                or page["siteUrl"] != first["siteUrl"]
                or page.get("dimensions") != ["country", "query"]
                or page.get("scope", "overall") != "overall" or page.get("type", "web") != "web"
                or page.get("dataState", "final") != "final" or page.get("filters")
                or page.get("startDate") != first["startDate"] or page.get("endDate") != first["endDate"]):
            raise SourceError("wrong_web_scope")
        rows = page.get("rows")
        if (not isinstance(rows, list) or page.get("rowCount", len(rows)) != len(rows)
                or page.get("startRow", offset) != offset):
            raise SourceError("invalid_web_page")
        for row in rows:
            keys = row.get("keys") if isinstance(row, dict) else None
            if not isinstance(keys, list) or len(keys) != 2 or not all(isinstance(k, str) for k in keys):
                raise SourceError("invalid_web_row")
            market, phrase = keys
            for country, code in COUNTRIES.items():
                if market.casefold() == code and phrase.casefold() in terms[country]:
                    matches[country].append({**row, "keys": [phrase]})
        offset += len(rows)
        if i + 1 < len(pages):
            if not rows or page.get("hasMore") is not True or page.get("nextStartRow") != offset:
                raise SourceError("invalid_web_pagination")
        elif page.get("hasMore") is not False or page.get("nextStartRow") is not None:
            complete = False
    metrics = {country: _query_metrics(matches[country], terms[country]) for country in COUNTRIES}
    window = {"start": start.isoformat(), "end": end.isoformat(), "timezone": "America/Los_Angeles",
              "complete_pages": complete}
    return window, metrics


def match_openseo_web(current, previous, pt_today):
    """Join both weeks to the 300 planned pairs, independently of the 20 legacy tests."""
    entries = read_strategy()
    terms = {c: {q["query"].casefold() for q in entries if q["country"] == c} for c in COUNTRIES}
    now, now_rows = _week(current, terms, pt_today)
    prior, prior_rows = _week(previous, terms, pt_today)
    current_site = (current[0] if isinstance(current, list) else current)["siteUrl"]
    previous_site = (previous[0] if isinstance(previous, list) else previous)["siteUrl"]
    if (current_site != previous_site or
            date.fromisoformat(now["start"]) - date.fromisoformat(prior["end"]) != timedelta(days=1)):
        raise SourceError("incompatible_web_windows")
    result = {"provider": "OpenSEO / Google Search Console Web", "property": current_site,
              "status": "ok" if now["complete_pages"] and prior["complete_pages"] else "partial",
              "data_window": now, "comparison_window": prior, "tracked": len(entries), "queries": entries}
    for period, rows in (("current", now_rows), ("previous", prior_rows)):
        for entry in entries:
            entry[period] = rows[entry["country"]][entry["query"].casefold()]
        observed = [q for q in entries if q[period]["status"] == "ok"]
        result[period + "_matches"] = len(observed)
        result[period + "_by_country"] = {
            country: {name: sum(q["country"] == country and q["brand_term"] == branded for q in observed)
                      for name, branded in (("branded", True), ("nonbranded", False))}
            for country in COUNTRIES}
    return result


def read_openseo_web(paths, today):
    if not paths:
        return {"status": "not_connected", "reason": "no_private_web_rows"}
    try:
        payloads = []
        for path in paths:
            with Path(path).open("rb") as stream:
                raw = stream.read(8_388_609)
            if len(raw) > 8_388_608:
                raise SourceError("web_file_too_large")
            payloads.append(json.loads(raw))
        return match_openseo_web(*payloads, today)
    except SourceError as err:
        return {"status": "error", "reason": err.code}
    except (OSError, ValueError, TypeError, KeyError, RecursionError, OverflowError, csv.Error):
        return {"status": "error", "reason": "invalid_web_input"}
