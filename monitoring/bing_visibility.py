"""Read Bing top queries and privately supplied Bing AI Performance timeline data."""
from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

from sources import SITE, SourceError, _aggregate, _bing_date, _bing_fetch, _number


def collect_bing(key, queries, today):
    """Keep the latest two dated provider snapshots. These are all-market top queries."""
    base = {"provider": "Bing Webmaster Tools / GetQueryStats", "property": SITE, "country": "ALL"}
    if not key:
        return {**base, "status": "not_connected", "reason": "api_key_not_configured"}
    try:
        terms = {q["query"].casefold(): q["query"] for q in queries}
        dates = {}
        for item in _bing_fetch(key, "GetQueryStats"):
            stamp = _bing_date(item["Date"])
            if stamp > today:
                raise SourceError("bing_future_date")
            rows = dates.setdefault(stamp, {})
            term = terms.get(item["Query"].strip().casefold())
            if not term:
                continue
            if term in rows:
                raise SourceError("bing_duplicate_query_row")
            position = item.get("AvgImpressionPosition")
            rows[term] = _aggregate([{"clicks": _number(item["Clicks"]),
                                       "impressions": _number(item["Impressions"]),
                                       "position": _number(position) if position is not None else None}])
        snapshots = [{"date": day.isoformat(), "queries": dates[day]}
                     for day in sorted(dates, reverse=True)[:2]]
        if not snapshots or not snapshots[0]["queries"]:
            return {**base, "status": "not_measured", "reason": "bing_no_matching_top_queries",
                    "snapshots": snapshots}
        return {**base, "status": "ok", "snapshots": snapshots}
    except SourceError as error:
        return {**base, "status": "error", "reason": error.code}
    except Exception:
        return {**base, "status": "error", "reason": "bing_query_collection_failed"}


def read_ai_timeline(path: Path, today: date):
    """Import one site-wide Bing AI Performance daily timeline for DUNE.

    Only an owner-designated timeline is supported. Never combine query and
    page breakdowns with totals, or infer product-specific citation counts.
    """
    if path.stat().st_size > 1_000_000:
        raise SourceError("ai_export_too_large")
    days = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        fields = [f.strip().casefold() for f in rows.fieldnames or []]
        if (len(set(fields)) != len(fields) or "date" not in fields or
                len({"citations", "total citations"} & set(fields)) != 1 or
                set(fields) - {"date", "citations", "total citations", "site", "cited pages"}):
            raise SourceError("ai_expected_daily_totals")
        rows.fieldnames = fields
        for row in rows:
            if None in row or row.get("site", SITE) not in (SITE, "energydune.com", SITE.rstrip("/")):
                raise SourceError("ai_invalid_site_or_row")
            day = date.fromisoformat(row["date"])
            count = row.get("total citations", row.get("citations"))
            if day > today or day in days or not count or not count.isascii() or not count.isdecimal():
                raise SourceError("ai_invalid_date_or_count")
            days[day] = int(count)
    if not days:
        raise SourceError("ai_empty_timeline")
    return {"provider": "Bing Webmaster Tools / AI Performance", "status": "ok",
            "property": SITE, "site_basis": "export" if "site" in fields else "owner_designated",
            "start": min(days).isoformat(), "end": max(days).isoformat(),
            "observed_days": len(days), "complete": len(days) == (max(days) - min(days)).days + 1,
            "citations": sum(days.values()), "daily": {day.isoformat(): days[day] for day in sorted(days)}}
