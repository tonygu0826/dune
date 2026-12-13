"""Optional public health indicators. Never send mail or invoke MCP tools."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
import json
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

URLS = {
    "enquiries": "https://energydune-enquiries.tonygu0826.workers.dev/health",
    "mcp": "https://energydune-mcp.tonygu0826.workers.dev/health",
    "insights": "https://energydune-insights.tonygu0826.workers.dev/health",
}
LABELS = {"enquiries": "询盘服务配置与限流", "mcp": "MCP 工具数量与限流", "insights": "访问统计服务"}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def evaluate(name, data):
    if not isinstance(data, dict):
        return "unknown"
    if name == "insights":
        if data.get("service", "energydune-insights") != "energydune-insights" or not data.get("status"):
            return "unknown"
        return "ok" if data["status"] == "ok" else "attention"
    if data.get("service") != "energydune-" + name:
        return "unknown"
    if data.get("status") != "ok":
        return "attention"
    if name == "enquiries":
        config = data.get("configured")
        ready = isinstance(config, dict) and all(config.get(k) is True for k in ("mailProvider", "sender", "rateLimiter"))
    else:
        rate = data.get("rate_limit")
        ready = isinstance(rate, dict) and rate.get("configured") is True and data.get("tools") == 5
    return "ok" if ready else "attention"


def check(name):
    url = URLS[name]
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "DUNE daily readiness/1.0"})
    try:
        with build_opener(NoRedirect()).open(request, timeout=5) as response:
            if response.status != 200 or response.geturl() != url:
                return "unknown"
            body = response.read(8193)
            if len(body) > 8192:
                return "unknown"
            return evaluate(name, json.loads(body))
    except HTTPError as exc:
        exc.close()
        return "attention" if exc.code == 503 else "unknown"
    except (URLError, OSError, HTTPException, ValueError, RecursionError):
        return "unknown"


def collect():
    with ThreadPoolExecutor(max_workers=len(URLS)) as pool:
        return dict(zip(URLS, pool.map(check, URLS)))


def render(services):
    if not services:
        return []
    labels = {"ok": "正常", "attention": "需核对", "unknown": "未核实"}
    results = "，".join(f"{label}{labels[services.get(key, 'unknown')]}" for key, label in LABELS.items())
    return [f"服务健康检查显示{results}。仅查询公开健康状态，未提交统计事件、读取私有指标、验证邮件送达或调用 MCP 工具。", ""]
