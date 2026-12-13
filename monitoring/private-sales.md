# Private daily counts for DUNE

Run only with an authorized Cloudflare D1 connection in the private conversation. Keep the public Actions job free of Cloudflare credentials and all traffic, sales and enquiry data. Never retrieve raw form contents, identifiers, addresses, customer details or provider messages for this report.

Use the previous **completed** local day in America/Toronto. Bind its YYYY-MM-DD to the first query. Bind both local midnights as Unix seconds to the second query, computing each midnight independently for daylight saving transitions. Only use the fixed queries below. If access or the data source is unavailable, label the result unknown and continue the daily report.

## Browser aggregates

Use the website statistics database `dune-site-insights`.

```sql
SELECT event, market, lang, source, page, product, SUM(count) AS n
FROM daily_counts WHERE day = ? GROUP BY event, market, lang, source, page, product;
```

Sum across dimensions for each event. Report views, estimated daily browsers, top sources and markets, most viewed grades, technical document clicks, list additions, form starts, submit attempts, accepted and failed attempts. One attempt can fail and later succeed. Do not add these outcomes together. Browser estimates use a local day marker. Opt-outs, blocked storage, blocked requests, bots, shared browsers and repeat visits affect interpretation. Report direct as direct or unknown. For an empty observation use “没有记录到事件” and do not infer zero human visitors.

## Private enquiry counts

Use the private enquiry database `dune-enquiry-records`.

```sql
SELECT notification_status, delivery_status, COUNT(*) AS n
FROM leads WHERE created_at >= ? AND created_at < ? GROUP BY notification_status, delivery_status;
SELECT last_error, checked_at FROM delivery_monitor WHERE singleton = 1;
```

Use the number of unique stored requests as the enquiry count. Show this separately from the browser counters and the provider acceptance count. Report failed notifications, delivery problems and unknown or unavailable acknowledgements. Acceptance does not prove delivery. For a nonzero observed browser denominator, give the ratio of accepted browser submissions to measured daily browsers as a percentage, labeled an estimate. A browser can make multiple requests. Do not infer a buyer identity, revenue or conversion from direct email. First day 2026-12-12 is partial and includes rollout testing. Do not spend credits or change any configuration.
