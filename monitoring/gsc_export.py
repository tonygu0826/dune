"""Read only an operator-designated DUNE Search Console Web CSV export ZIP.

Native CSV exports do not authenticate the property. Never infer it from the
archive filename. Keep both the ZIP and the filtered results private.
"""
from __future__ import annotations

import csv
from datetime import date, datetime
from io import StringIO
import math
import re
from urllib.parse import urlsplit
from zipfile import ZipFile

from sources import GSC_PROPERTIES, SourceError

MIB = 1024 * 1024
COUNTRIES = {"united states": "US", "united states of america": "US", "us": "US",
             "usa": "US", "canada": "CA", "ca": "CA", "can": "CA", "all countries": "ALL"}


def _table(archive, name, first, required=()):
    with archive.open(name) as stream:
        data = stream.read(4 * MIB + 1)
    if len(data) > 4 * MIB:
        raise SourceError("gsc_export_too_large")
    reader = csv.reader(StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, [])
    if (not header or header[0] != first or len(set(header)) != len(header)
            or not set(required).issubset(header)
            or not set(header).issubset({first, *required, "Clicks", "Impressions", "CTR", "Position"})):
        raise SourceError("gsc_export_invalid_columns")
    seen = set()
    for values in reader:
        if not values:
            continue
        if len(values) != len(header) or not values[0].strip():
            raise SourceError("gsc_export_invalid_row")
        key = values[0].strip().casefold()
        if key in seen:
            raise SourceError("gsc_export_duplicate_row")
        seen.add(key)
        yield dict(zip(header, values))


def _day(value):
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    raise SourceError("gsc_export_invalid_date")


def _scope(archive, today):
    filters = {r["Filter"].strip().casefold(): r["Value"].strip()
               for r in _table(archive, "Filters.csv", "Filter", ("Value",))}
    if (filters.keys() - {"search type", "date", "country", "property", "site"}
            or filters.get("search type", "").casefold() != "web"
            or any(filters[k] not in GSC_PROPERTIES for k in ("property", "site") if k in filters)):
        raise SourceError("gsc_export_wrong_scope")
    country = COUNTRIES.get(filters.get("country", "all countries").casefold())
    if not country:
        raise SourceError("gsc_export_wrong_country")
    days = [_day(r["Date"]) for r in _table(archive, "Chart.csv", "Date")]
    if not days or max(days) > today or len(days) != len(set(days)):
        raise SourceError("gsc_export_invalid_dates")
    start, end = min(days), max(days)
    label = filters.get("date", "")
    relative = re.fullmatch(r"Last ([1-9]\d*) (day|month)s?", label, re.I)
    if relative:
        # Sparse reports may omit dates, but cannot exceed the selected range.
        limit = int(relative[1]) * (31 if relative[2].lower() == "month" else 1)
        if (end - start).days >= limit:
            raise SourceError("gsc_export_wrong_date_range")
    elif label:
        bounds = re.split(r"\s+[-–]\s+", label)
        if len(bounds) != 2 or (_day(bounds[0]), _day(bounds[1])) != (start, end):
            raise SourceError("gsc_export_wrong_date_range")
    if "Pages.csv" in archive.namelist():
        for row in _table(archive, "Pages.csv", "Top pages"):
            host = urlsplit(row["Top pages"]).hostname or ""
            if host != "energydune.com" and not host.endswith(".energydune.com"):
                raise SourceError("gsc_export_wrong_site")
    return start, end, country


def _count(value):
    if not re.fullmatch(r"(?:\d+|\d{1,3}(?:,\d{3})+)", value):
        raise SourceError("gsc_export_invalid_metric")
    return int(value.replace(",", ""))


def read_export(path, queries, today: date) -> dict:
    """Return matching terms only. ALL is the unfiltered global view."""
    try:
        if path.stat().st_size > 8 * MIB:
            raise SourceError("gsc_export_too_large")
        with ZipFile(path) as archive:
            files = archive.infolist()
            if (len(files) > 32 or sum(f.file_size for f in files) > 16 * MIB
                    or any(f.file_size > 4 * MIB for f in files)):
                raise SourceError("gsc_export_too_large")
            if (len({f.filename.casefold() for f in files}) != len(files)
                    or any("/" in f.filename or "\\" in f.filename or f.flag_bits & 1 for f in files)):
                raise SourceError("gsc_export_invalid_archive")
            start, end, country = _scope(archive, today)
            terms = {q["query"].casefold(): q["query"] for q in queries
                     if country == "ALL" or q["requested_country"] == country}
            matches = []
            for row in _table(archive, "Queries.csv", "Top queries", ("Clicks", "Impressions", "Position")):
                term = terms.get(row["Top queries"].casefold())
                if term is None:
                    continue
                position = float(row["Position"])
                if not math.isfinite(position) or position < 1:
                    raise SourceError("gsc_export_invalid_metric")
                matches.append({"query": term, "clicks": _count(row["Clicks"]),
                                "impressions": _count(row["Impressions"]), "average_position": position})
            return {"provider": "Google Search Console", "country": country, "queries": matches,
                    "start": start.isoformat(), "end": end.isoformat(), "site_verified": False,
                    "site_note": "仅限用户确认为 DUNE 的原生导出，CSV 本身不能验证站点身份。"}
    except SourceError:
        raise
    except Exception:
        # Do not include filenames, private search terms or raw CSV cells.
        raise SourceError("gsc_export_invalid") from None
