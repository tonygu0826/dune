"""Private Search Console observations. Never log or upload the returned data."""
from __future__ import annotations

import re

from sources import (
    GSC_PROPERTIES, SITE, SourceError, _aggregate, _google_rows,
    _make_google_session, _number, _parse_service_account,
)

COUNTRIES = {"US": "usa", "CA": "can"}


def _unavailable(status="not_measured", reason="google_no_rows"):
    return {"status": status, "reason": reason}


def _payload(window, country, terms=None):
    filters = [{"dimension": "country", "operator": "equals", "expression": COUNTRIES[country]}]
    payload = {"startDate": window["start"], "endDate": window["end"],
               "type": "web", "dataState": "final", "rowLimit": 1,
               "dimensionFilterGroups": [{"groupType": "and", "filters": filters}]}
    if terms is None:
        # Google AI feature impressions are links shown. There is no position
        # or individual answer/citation field in this scope.
        payload["scope"] = "generativeAi"
        return payload
    # Escape RE2 metacharacters and anchor the entire list. Never request
    # unrestricted search terms, even if the input file is empty.
    if not terms:
        raise SourceError("google_empty_query_list")
    expression = "(?i)^(" + "|".join(re.escape(term) for term in terms) + ")$"
    if len(expression) > 4096:
        raise SourceError("google_query_filter_too_long")
    filters.append({"dimension": "query", "operator": "includingRegex", "expression": expression})
    payload.update(dimensions=["query"], rowLimit=1000)
    return payload


def _counts(row):
    return {"clicks": _number(row.get("clicks")), "impressions": _number(row.get("impressions"))}


def _query_metrics(rows, terms):
    groups = {term.casefold(): [] for term in terms}
    seen = set()
    for row in rows:
        keys = row.get("keys")
        if (not isinstance(keys, list) or len(keys) != 1 or not isinstance(keys[0], str)
                or keys[0].casefold() not in groups or keys[0] in seen):
            raise SourceError("google_invalid_query_response")
        seen.add(keys[0])
        counts = _counts(row)
        position = _number(row["position"]) if row.get("position") is not None else None
        if position is not None and position < 1:
            raise SourceError("google_invalid_position")
        groups[keys[0].casefold()].append({**counts, "position": position})
    return {term: {"status": "ok", **_aggregate(values)} if values else _unavailable()
            for term, values in groups.items()}


def _read(session, property_id, window, country, entries, period, ai):
    # A provider error in one scope must not discard measurements from another.
    terms = [entry["query"] for entry in entries]
    if terms:
        try:
            rows = _google_rows(session, property_id, _payload(window, country, terms))
            metrics = _query_metrics(rows, terms)
            for entry in entries:
                entry[period] = metrics[entry["query"].casefold()]
        except SourceError as error:
            for entry in entries:
                entry[period] = _unavailable("error", error.code)
    try:
        rows = _google_rows(session, property_id, _payload(window, country))
        ai[period] = {"status": "ok", **_counts(rows[0])} if rows else _unavailable()
    except SourceError as error:
        ai[period] = _unavailable("error", error.code)


def collect_google(environ, current, previous, queries):
    """Return private query-level Web performance and country-level AI traffic.

    Each query has current/previous results. The independent generative_ai
    section is indexed by US/CA, then period. Missing rows have no metrics.
    The caller supplies the two Pacific date windows from sources._windows.
    """
    property_id = environ.get("GSC_PROPERTY") or SITE
    windows = {"current": current, "previous": previous}
    ai = {country: {} for country in COUNTRIES}
    entries = [{"id": q.get("id"), "query": q.get("query"), "country": q.get("requested_country")}
               for q in queries]
    result = {"provider": "Google Search Console",
              "property": property_id if property_id in GSC_PROPERTIES else None,
              "data_window": current, "comparison_window": previous,
              "queries": entries, "generative_ai": ai}

    def unavailable(status, reason):
        for item in [*entries, *ai.values()]:
            for period in windows:
                item[period] = _unavailable(status, reason)
        return {**result, **_unavailable(status, reason)}

    raw = environ.get("GSC_SERVICE_ACCOUNT_JSON")
    if not raw:
        return unavailable("not_connected", "service_account_not_configured")
    if property_id not in GSC_PROPERTIES:
        return unavailable("error", "unapproved_google_property")
    if not entries or any(not q["id"] or q["country"] not in COUNTRIES
                          or not isinstance(q["query"], str) or not q["query"].strip()
                          for q in entries):
        return unavailable("error", "google_invalid_query_list")
    session = None
    try:
        session = _make_google_session(_parse_service_account(raw))
        for country in COUNTRIES:
            selected = [q for q in entries if q["country"] == country]
            for period, window in windows.items():
                _read(session, property_id, window, country, selected, period, ai[country])
    except SourceError as error:
        return unavailable("error", error.code)
    except Exception:
        return unavailable("error", "google_collection_failed")
    finally:
        if session is not None:
            try:
                session.close()
            except Exception:
                pass

    observations = [item[period] for item in [*entries, *ai.values()] for period in windows]
    statuses = {obs["status"] for obs in observations}
    if "ok" in statuses:
        result["status"] = "ok" if statuses == {"ok"} else "partial"
    elif "error" in statuses:
        result.update(next(obs for obs in observations if obs["status"] == "error"))
    else:
        result.update(_unavailable())
    return result
