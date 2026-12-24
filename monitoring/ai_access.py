"""Static policy and public bilingual knowledge checks. Never impersonate a bot or follow feed links."""
import json
import re

FEEDS = {"llms": "/llms.txt", "llms_full": "/llms-full.txt", "products": "/products.json",
         "faq": "/faq.json", "company": "/company.json"}
CONTROLS = ("Google-Extended", "Applebot-Extended")
USER_DIRECTED = ("ChatGPT-User", "Claude-User", "Perplexity-User")
TRAINING = ("GPTBot", "ClaudeBot", "meta-externalagent", "CCBot", *CONTROLS)
THIRD_PARTY = ("/documents/sinopec/", "/assets/sinopec/")
LANGS = ("en", "fr")


def _text(item, *fields):
    return isinstance(item, dict) and all(isinstance(item.get(k), str) and item[k].strip() for k in fields)


def _valid(key, resource, origin, urls):
    """Check data shapes and source links without copying response content into the report."""
    body = resource["body"]
    mime = resource.get("headers", {}).get("content-type", "").partition(";")[0].strip().lower()
    terms = {"en": origin + "/terms.html#ai-use", "fr": origin + "/terms-fr.html#ai-use"}
    details = {u for u in urls if re.fullmatch(r"/(?:fr/)?products/sinopec/[a-z0-9-]+/", u[len(origin):])}
    if "\ufffd" in body:
        return False
    if key in ("llms", "llms_full"):
        if mime != "text/plain" or "DUNE" not in body:
            return False
        if key == "llms":
            return all(origin + path in body for name, path in FEEDS.items() if name != "llms")
        return len(details) == 34 and all(link in body for link in (*details, *terms.values()))
    if mime != "application/json":
        return False
    data = json.loads(body)
    if not (isinstance(data, dict) and data.get("schema_version") == 1 and data.get("languages") == list(LANGS)
            and data.get("terms") == terms and _text(data.get("ai_use"), *LANGS)):
        return False
    if key == "company":
        company = data["company"]
        return (_text(company, "name", "legal_name") and all(
            _text(company[lang], "url", "description") and company[lang]["url"] in urls for lang in LANGS))
    if key == "faq":
        items = data["questions"]
        return isinstance(items, list) and bool(items) and all(
            _text(row[lang], "url", "question", "answer") and row[lang]["url"].split("#")[0] in urls
            for row in items for lang in LANGS)
    rows = data["products"]
    if not isinstance(rows, list) or len(rows) != 17:
        return False
    slugs = {row["slug"] for row in rows}
    return len(slugs) == 17 and len(details) == 34 and all(
        _text(row, "slug", "name", "grade") and row["compare_with"] in slugs and row["compare_with"] != row["slug"]
        and _text(row[lang], "url", "description")
        and row[lang]["url"] == origin + prefix + "products/sinopec/" + row["slug"] + "/"
        and row[lang]["url"] in details
        for row in rows for lang, prefix in (("en", "/"), ("fr", "/fr/")))


def inspect(origin, resources, urls, policy, crawlers, issue):
    issues, feeds = [], {}
    for key, path in FEEDS.items():
        resource = resources[key]
        status = resource.get("status")
        valid = None
        if status == 200:
            try:
                valid = _valid(key, resource, origin, urls)
            except (KeyError, TypeError, ValueError, RecursionError):
                valid = False
        if valid is not True:
            issues.append(issue("ai-feed", "warning", "Could not verify the public feed, its format or bilingual links", origin + path))
        blocked = None if policy is None else [bot for bot in crawlers if not policy.can_fetch(bot, origin + path)]
        for bot in blocked or ():
            issues.append(issue("robots-block-" + bot.lower(), "warning", f"robots.txt disallows {bot} for this public feed", origin + path))
        feeds[path[1:]] = {"status": status, "valid": valid, "blocked": blocked}

    # Cloudflare can inject separate usage signals at the edge. Report conflicts
    # without treating these non-standard signals as robots path directives.
    conflicts = None
    if resources["robots"].get("status") == 200:
        conflicts = set()
        for line in resources["robots"]["body"].splitlines():
            name, _, values = line.partition("#")[0].lower().partition(":")
            if name.strip() == "content-signal":
                for field in values.split(","):
                    usage, _, value = field.partition("=")
                    if usage.strip() in ("search", "ai-input", "ai-train") and value.strip() == "no":
                        conflicts.add(usage.strip())
        conflicts = sorted(conflicts)
        if conflicts:
            issues.append(issue("ai-signal", "warning", "Check restrictive Content-Signal for " + ", ".join(conflicts), origin + "/robots.txt"))
    result = {"feeds": feeds, "controls": CONTROLS, "user_directed": USER_DIRECTED,
              "restrictive_signals": conflicts}
    # These are policy lookups in memory. No API, assets, or supplier documents are requested.
    for key, bots, paths in (("api_excluded", (*crawlers, "*"), ("/api/",)),
                             ("training_assets_excluded", TRAINING, THIRD_PARTY)):
        allowed = None if policy is None else [bot for bot in bots if any(
            policy.can_fetch(bot, origin + path) for path in paths)]
        result[key] = None if allowed is None else not allowed
        if allowed:
            issues.append(issue("ai-" + key, "warning", "Expected robots exclusion missing for " + ", ".join(allowed), origin + "/robots.txt"))
    return result, issues


def render(result, delta):
    lines = ["", "### AI 抓取与双语知识库", "",
             "Google-Extended 和 Applebot-Extended 是用途控制标记。用户发起的访问可能不遵循 robots.txt。"
             "规则检查和公开文件读取均不能证明真实爬取、收录、引用或模型训练。"]
    if not result:
        return lines + ["本轮知识库与授权范围未核实。"]
    labels = {True: "通过", False: "需核对", None: "未知"}
    for path in FEEDS.values():
        item = result["feeds"][path[1:]]
        blocked = item["blocked"]
        access = "未知" if blocked is None else f"受限 {len(blocked)} 项"
        lines.append(f"- {path}　HTTP {item['status'] or '未知'}，内容及链接{labels[item['valid']]}，robots 规则{access}。")
    lines.append(f"- robots 规则排除 API {labels[result['api_excluded']]}，训练用途排除第三方图片及文件{labels[result['training_assets_excluded']]}。"
                 "访问控制仍须由服务端执行。")
    if result.get("restrictive_signals"):
        lines.append("- 检测到 Content-Signal 限制，请核对用途范围和边缘配置。")
    if delta.get("baseline_available"):
        def count(field):
            return sum(i["code"].startswith(("ai-", "robots-block-", "robots-unavailable")) for i in delta.get(field, []))
        lines.append(f"- 较上次新增检查问题 {count('new_issues')} 项，已消失 {count('resolved_issues')} 项。首次纳入的检查项无历史对照。")
    return lines
