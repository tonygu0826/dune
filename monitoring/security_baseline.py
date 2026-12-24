"""DUNE public-page policy and script checks. No JavaScript execution."""
import re
from urllib.parse import urljoin, urlsplit

ORIGIN = "https://energydune.com"
PRIVACY = {ORIGIN + "/privacy.html", ORIGIN + "/privacy-fr.html"}
TERMS = {ORIGIN + "/terms.html", ORIGIN + "/terms-fr.html"}
LEGAL = PRIVACY | TERMS
MAIL = {ORIGIN + "/mail/", ORIGIN + "/fr/mail/"}
GUIDES = {ORIGIN + "/guides/lubricant-selection/", ORIGIN + "/fr/guides/lubricant-selection/"}
ENDPOINT = ORIGIN + "/api/enquiries"
EVENTS = ORIGIN + "/api/analytics"
CSP = ("default-src 'none'; base-uri 'none'; object-src 'none'; script-src 'self'; "
       "style-src 'self'; img-src 'self'; worker-src 'none'; form-action 'self'; connect-src ")
PAGE = {"https": "HTTPS 200", "csp": "页面 CSP", "referrer": "no-referrer",
        "scripts": "无跨源或内联执行脚本", "integrity": "脚本完整性标记", "enquiry": "询盘目标"}
ASSETS = ("app.js", "catalogue.js", "quote-state.js", "tracking.js", "equipment.js")
SCRIPT = re.compile(r"/([a-z.-]+)\?v=([a-f0-9]{12})")
HEADERS = {"hsts": "HSTS", "framing": "防嵌入", "nosniff": "nosniff", "permissions": "Permissions-Policy"}


def edge_challenge(headers):
    """An explicit challenge is not a representation of the requested resource."""
    return any(k.lower() == "cf-mitigated" and str(v).strip().lower() == "challenge"
               for k, v in (headers or {}).items())


def response_checks(headers):
    """Reduce response headers to booleans before serialisation. Never publish raw policies."""
    headers = {name.lower(): str(value) for name, value in headers.items()}
    age = re.search(r"(?:^|;)\s*max-age\s*=\s*([0-9]+)\s*(?:;|$)", headers.get("strict-transport-security", ""), re.I)
    ancestors = re.search(r"(?:^|;)\s*frame-ancestors\s+'(?:none|self)'\s*(?:;|$)",
                          headers.get("content-security-policy", ""), re.I)
    return {
        "hsts": bool(age and age[1].strip("0")),
        "framing": bool(ancestors) or headers.get("x-frame-options", "").strip().lower() in {"deny", "sameorigin"},
        "nosniff": headers.get("x-content-type-options", "").strip().lower() == "nosniff",
        "permissions": bool(re.search(r"(?:^|,)\s*[a-z-]+\s*=\s*\(\s*\)\s*(?:,|$)",
                                      headers.get("permissions-policy", ""), re.I)),
    }


def same_origin(src):
    if not src or "\\" in src or any(ord(c) < 33 for c in src):
        return False
    try:
        parsed = urlsplit(urljoin(ORIGIN + "/", src))
        return parsed.scheme == "https" and parsed.netloc.lower() in {"energydune.com", "energydune.com:443"}
    except ValueError:
        return False


class Markup:
    def __init__(self):
        self.policy, self.referrer, self.endpoint = [], [], []
        self.early = self.scripts = self.integrity = True
        self.has_script = False
        self.pins = []

    def observe(self, tag, attrs, in_head):
        if tag == "meta":
            name = (attrs.get("name") or "").lower()
            content = (attrs.get("content") or "").strip()
            if (attrs.get("http-equiv") or "").lower() == "content-security-policy":
                self.policy.append(content if in_head and self.early else "")
            if name == "referrer":
                self.referrer.append(content if in_head and self.early else "")
            if name == "dune-enquiry-endpoint":
                self.endpoint.append(content if in_head else "")
        if tag in ("script", "link", "style"):
            self.early = False
        if tag == "script":
            if "src" in attrs:
                self.has_script = True
                self.scripts &= same_origin(attrs["src"])
                sri = attrs.get("integrity") or ""
                src = SCRIPT.fullmatch(attrs["src"] or "")
                if src and src[1] in ASSETS and re.fullmatch(r"sha384-[A-Za-z0-9+/]{64}", sri):
                    self.pins.append((src[1], src[2], sri))
                else:
                    self.integrity = False
            elif (attrs.get("type") or "").lower() != "application/ld+json":
                self.scripts = False

    def checks(self, url):
        mail = url in MAIL
        connect = "'none'" if url in LEGAL else EVENTS
        if mail:
            connect = ENDPOINT + " " + EVENTS
        checks = {"csp": self.policy == [CSP + connect],
                  "referrer": self.referrer == ["no-referrer"], "scripts": self.scripts}
        if url not in TERMS or self.has_script:
            names = [name for name, _, _ in self.pins]
            # The equipment selector consumes quote state on the two guides only.
            if url in GUIDES:
                expected = names == ["quote-state.js", "equipment.js", "tracking.js"]
            elif url in PRIVACY:
                expected = names == ["tracking.js"]
            else:
                expected = (url not in TERMS and "equipment.js" not in names
                            and names.count("tracking.js") == 1 and len(names) > 1)
            checks["integrity"] = self.integrity and expected
        if mail or self.endpoint:
            checks["enquiry"] = mail and self.endpoint == [ENDPOINT]
        return checks


def summarize(site, previous):
    pages = {p["url"]: p.get("security", {}) for p in site.get("pages", [])}
    old = {p["url"]: p["security"] for p in (previous or {}).get("pages", [])
           if isinstance(p.get("security"), dict)}
    counts, regressions = {}, {}
    for key in (*PAGE, *HEADERS):
        targets = pages
        if key == "enquiry":
            targets = MAIL | {url for url, values in pages.items() if key in values}
        elif key == "integrity":
            targets = [url for url, values in pages.items() if url not in TERMS or key in values]
        observed = {url: pages[url][key] for url in targets if key in pages.get(url, {})}
        counts[key] = {"ok": sum(observed.values()), "observed": len(observed), "expected": len(targets)}
        lost = sum(old.get(url, {}).get(key) is True and not ok for url, ok in observed.items())
        if lost:
            regressions[key] = lost
    partial = not site.get("summary", {}).get("sitemap_valid") or any(
        i["code"] in {"sitemap-cap", "sitemap-external-url"} for i in site.get("issues", []))

    def status(keys, missing):
        if not any(counts[k]["observed"] for k in keys):
            return "unknown"
        if any(counts[k]["ok"] < counts[k]["observed"] for k in keys):
            return missing
        if partial or any(counts[k]["observed"] < counts[k]["expected"] for k in keys):
            return "incomplete"
        return "ok"

    checks = site.get("asset_checks", {})
    prior = (previous or {}).get("asset_checks") or {}
    checked = [checks.get(name) for name in ASSETS if checks.get(name) is not None]
    asset_status = ("attention" if False in checked else "ok" if len(checked) == len(ASSETS)
                    else "incomplete" if checked else "unknown")
    assets = {"status": asset_status, "ok": sum(checked), "observed": len(checked), "expected": len(ASSETS),
              "checks": checks, "regressions": [name for name in ASSETS
                                                if prior.get(name) is True and checks.get(name) is False]}
    state = status(PAGE, "attention")
    if asset_status == "attention":
        state = "attention"
    elif state == "ok" and "asset_checks" in site and asset_status != "ok":
        state = "incomplete"

    return {"status": state, "assets": assets, "pages": len(pages), "partial_sitemap": partial,
            "coverage": {k: counts[k] for k in PAGE}, "platform": {k: counts[k] for k in HEADERS},
            "platform_status": status(HEADERS, "pending"), "regressions": regressions}


def render(result):
    lines = ["## 网站安全基线", ""]
    if not result or result["status"] == "unknown":
        return lines + ["未获得可用的安全观测，页面与平台响应头覆盖未知。", ""]
    labels = {"ok": "符合基线", "attention": "需核对", "incomplete": "覆盖不全", "pending": "待办", "unknown": "未知"}
    for heading, state, keys, group in (("页面", "status", PAGE, "coverage"),
                                        ("平台响应头", "platform_status", HEADERS, "platform")):
        parts = []
        for key, label in keys.items():
            count = result[group][key]
            unknown = count["expected"] - count["observed"]
            suffix = f"（未知 {unknown}）" if unknown else ""
            parts.append(f"{label} {count['ok']}/{count['expected']}{suffix}")
        lines.append(f"- {heading}（{labels[result[state]]}）　" + "，".join(parts) + "。")
    assets = result.get("assets")
    if assets:
        details = [f"{name} {'不符' if assets['checks'].get(name) is False else '未核实'}"
                   for name in ASSETS if assets["checks"].get(name) is not True]
        lines.append(f"- 脚本字节校验（{labels[assets['status']]}）　SHA-384 与版本号匹配 "
                     f"{assets['ok']}/{assets['expected']}" + ("，" + "，".join(details) if details else "") + "。")
        if assets["regressions"]:
            lines.append("- 上次匹配、本次不符的脚本有 " + "、".join(assets["regressions"]) + "。")
    if result["partial_sitemap"]:
        lines.append("- 站点地图覆盖不全，此处仅列本次检查范围。")
    if result["regressions"]:
        names = PAGE | HEADERS
        lines.append("- 与上次快照相比，由符合变为不符合的页面有 " +
                     "，".join(f"{names[k]} {n} 页" for k, n in result["regressions"].items()) + "。")
    return lines + ["", "仅核对公开网页声明、响应头和脚本字节。未执行脚本、提交询盘或测试漏洞。", ""]
