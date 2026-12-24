async () => {
  // For Cloudflare execute. Read-only GraphQL aggregation for the last Toronto day.
  const zoneName = "energydune.com";
  const local = new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/Toronto", year: "numeric", month: "2-digit", day: "2-digit",
    hourCycle: "h23", hour: "2-digit"
  });
  const parts = date => Object.fromEntries(local.formatToParts(date).map(x => [x.type, x.value]));
  const { year, month, day } = parts(new Date());
  // 05:00 UTC is 00:00 or 01:00 local at these dates. Resolve both midnights
  // independently so DST days cover 23 or 25 hours as appropriate.
  const midnight = offset => {
    const probe = Date.UTC(+year, +month - 1, +day + offset, 5);
    const time = probe - Number(parts(new Date(probe)).hour) * 3600000;
    if (parts(new Date(time)).hour !== "00") throw Error("Invalid local midnight");
    return new Date(time).toISOString().replace(".000Z", "Z");
  };
  const start = midnight(-1), end = midnight(0);
  const zones = await cloudflare.request({method: "GET", path: "/zones", query: {name: zoneName}});
  const zone = zones.result.find(z => z.name === zoneName && z.status === "active");
  if (!zone) throw Error("DUNE zone unavailable");
  // Filter by public bot tokens only. No raw agent strings or request details
  // are returned. Google-Extended and Applebot-Extended are not HTTP agents.
  const names = [
    "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot",
    "Claude-User", "PerplexityBot", "Perplexity-User", "meta-externalagent", "meta-externalfetcher",
    "Meta-WebIndexer", "CCBot", "Googlebot", "Applebot", "bingbot",
    "GoogleOther", "Amazonbot", "MistralAI-User", "Google-CloudVertexBot", "DuckAssistBot"
  ];
  const results = {}, unavailable = [];
  for (let i = 0; i < names.length; i += 10) {
    const batch = names.slice(i, i + 10);
    const fields = batch.map((name, index) =>
      `a${index}:httpRequestsAdaptiveGroups(limit:1000, filter:{
        datetime_geq:"${start}",datetime_lt:"${end}",requestSource:"eyeball",
        clientRequestHTTPHost:"${zoneName}",clientRequestHTTPMethodName_in:["GET","HEAD"],
        clientRequestPath_notlike:"/api/%",userAgent_like:"%${name}%"
      }){count dimensions{verifiedBotCategory edgeResponseStatus securityAction} avg{sampleInterval}}`
    ).join("\n");
    const query = `query($zoneTag:string!){viewer{zones(filter:{zoneTag:$zoneTag}){${fields}}}}`;
    let data;
    try {
      data = await cloudflare.request({
        method: "POST", path: "/graphql", body: {query, variables: {zoneTag: zone.id}}
      });
    } catch {
      unavailable.push(...batch);
      continue;
    }
    const result = data?.data?.viewer?.zones?.[0];
    if (data?.errors?.length || !result) {
      unavailable.push(...batch);
      continue;
    }
    for (const [index, name] of batch.entries()) {
      const rows = result["a" + index];
      if (!Array.isArray(rows) || rows.length >= 1000 || rows.some(r => !Number.isFinite(r.count) || !r.dimensions)) {
        unavailable.push(name);
        continue;
      }
      results[name] = rows.map(r => ({
        count: r.count, category: r.dimensions.verifiedBotCategory,
        status: r.dimensions.edgeResponseStatus, action: r.dimensions.securityAction,
        sampleInterval: r.avg?.sampleInterval
      }));
    }
  }
  return {zone: zoneName, start, end, results, unavailable};
}
