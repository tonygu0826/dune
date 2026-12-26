async () => {
  // Private Cloudflare execute only. Reuse the bound SELECTs in private-sales.md.
  const zone = "America/Toronto", firstFullDay = "2026-12-13";
  const local = new Intl.DateTimeFormat("en-CA", {
    timeZone: zone, year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", hourCycle: "h23"
  });
  const parts = ms => Object.fromEntries(local.formatToParts(ms).map(x => [x.type, x.value]));
  const {year, month, day} = parts(Date.now());
  const days = Array.from({length: 57}, (_, i) => {
    // At 05:00 UTC Toronto is either midnight or 01:00. Resolve each boundary separately.
    const t = Date.UTC(+year, +month - 1, +day - 56 + i, 5);
    const midnight = t - Number(parts(t).hour) * 3600000;
    if (parts(midnight).hour !== "00") throw Error("Invalid Toronto midnight");
    return {date: new Date(t).toISOString().slice(0, 10), seconds: String(midnight / 1000)};
  });
  const windows = [[49,56], [42,49], [28,56], [0,28]].map(([start,end]) => {
    const data = days.slice(start,end).filter(d => d.date >= firstFullDay);
    return {
      start: days[start].date, through: days[end-1].date,
      coveredFrom: data[0]?.date ?? null, eligibleDays: data.length,
      fullPeriod: data.length === end - start, browser: null, leads: null
    };
  });

  const root = "/accounts/" + accountId + "/d1/database";
  const find = async name => {
    const {result} = await cloudflare.request({method:"GET", path:root, query:{name}});
    const matches = result.filter(db => db.name === name);
    if (matches.length !== 1 || !matches[0].uuid) throw Error("Database unavailable");
    return root + "/" + matches[0].uuid + "/query";
  };
  const batch = async (path, sql, bindings) => {
    const body = {batch: bindings.map(params => ({sql, params}))};
    const {result} = await cloudflare.request({method:"POST", path, body});
    if (result.length !== bindings.length || result.some(r => !r.success ||
        !Array.isArray(r.results) || r.results.some(x => !Number.isSafeInteger(x.n) || x.n < 0))) {
      throw Error("Unverified batch");
    }
    return result.map(r => r.results);
  };

  const eventSQL = "SELECT event, market, lang, source, page, product, SUM(count) AS n " +
    "FROM daily_counts WHERE day = ? GROUP BY event, market, lang, source, page, product;";
  const events = ["visitor","view","document","add","start","submit","accepted","failed"];
  const summarize = rows => {
    if (!rows.length) return null;
    const totals = Object.fromEntries(events.map(k => [k,0]));
    for (const r of rows) {
      if (!events.includes(r.event)) throw Error("Unknown event");
      totals[r.event] += r.n;
    }
    totals.acceptedPct = totals.visitor ? 100 * totals.accepted / totals.visitor : null;
    return totals;
  };
  const observed = new Map(), eligible = days.slice(0,-1).filter(d => d.date >= firstFullDay);
  if (eligible.length) {
    try {
      const path = await find("dune-site-insights");
      for (let i = 0; i < eligible.length; i += 14) {
        const group = eligible.slice(i,i+14);
        try {
          const results = await batch(path, eventSQL, group.map(d => [d.date]));
          group.forEach((d,j) => observed.set(d.date,results[j]));
        } catch { /* Unknown dates stay absent. */ }
      }
      for (const w of windows.filter(v => v.eligibleDays)) {
        const dates = eligible.filter(d => d.date >= w.start && d.date <= w.through);
        if (dates.some(d => !observed.has(d.date))) continue;
        const emptyDays = dates.filter(d => !observed.get(d.date).length).map(d => d.date);
        const rows = dates.flatMap(d => observed.get(d.date));
        w.browser = {emptyDays, global:summarize(rows),
          US:summarize(rows.filter(r => r.market === "US")),
          CA:summarize(rows.filter(r => r.market === "CA"))};
      }
    } catch { /* Leave unverifiable totals unknown. */ }
  }
  const leadSQL = "SELECT notification_status, delivery_status, COUNT(*) AS n " +
    "FROM leads WHERE created_at >= ? AND created_at < ? GROUP BY notification_status, delivery_status;";
  const active = windows.filter(w => w.eligibleDays);
  if (active.length) {
    try {
      const path = await find("dune-enquiry-records");
      const bounds = active.map(w => [days.find(d => d.date === w.coveredFrom).seconds,
        days[days.findIndex(d => d.date === w.through) + 1].seconds]);
      const groups = await batch(path, leadSQL, bounds);
      active.forEach((w,i) => {
        w.leads = {globalStored: groups[i].reduce((n,r) => n+r.n,0), statuses: groups[i]};
      });
    } catch { /* Missing lead totals remain null. */ }
  }
  return {zone, firstFullDay, windows};
}
