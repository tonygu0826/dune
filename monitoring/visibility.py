"""Private DUNE search and AI evidence. No browser login or public uploads."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime
import json
import os
from pathlib import Path
import tempfile
from zoneinfo import ZoneInfo

from bing_visibility import collect_bing, read_ai_timeline
from google_visibility import collect_google
from private_keywords import read_openseo_web
from sources import SourceError, _windows

ROOT = Path(__file__).resolve().parent
TORONTO = ZoneInfo("America/Toronto")


def _import(reader, path, *args):
    if not path:
        return {"status": "not_connected", "reason": "no_export"}
    try:
        return {"status": "ok", **reader(Path(path), *args)}
    except SourceError as err:
        return {"status": "error", "reason": err.code}
    except (OSError, ValueError, TypeError, csv.Error):
        return {"status": "error", "reason": "unreadable_export"}


def collect(queries, now, env, *, gsc_exports=(), bing_ai=None, openseo_web=None):
    if now.tzinfo is None:
        raise ValueError("A timezone is required")
    now = now.astimezone(TORONTO)
    current, previous = _windows(now)
    today_pt = now.astimezone(ZoneInfo("America/Los_Angeles")).date()
    exports = []
    if gsc_exports:
        from gsc_export import read_export
        exports = [_import(read_export, path, queries, today_pt)
                   for path in gsc_exports]
    return {"checked_at": now.isoformat(timespec="seconds"),
            "google": collect_google(env, current, previous, queries),
            "google_exports": exports,
            "google_strategy": read_openseo_web(openseo_web, today_pt),
            "bing": collect_bing(env.get("BING_WEBMASTER_API_KEY"), queries, now.date()),
            "bing_ai": _import(read_ai_timeline, bing_ai, now.date())}


def _position(metrics):
    position = metrics.get("average_position")
    return "—" if position is None else f"{position:.2f}"


def _status(observation):
    return {"ok": "已获取", "partial": "部分可用", "not_connected": "未接入",
            "error": "读取失败", "not_measured": "未返回匹配数据"}[observation["status"]]


def _line(term, row):
    return f"- {term}　平均位置 {_position(row)}，曝光 {row['impressions']:g}，点击 {row['clicks']:g}"


def render(data):
    google, bing, ai = data["google"], data["bing"], data["bing_ai"]
    window, prior = google["data_window"], google["comparison_window"]
    lines = ["# DUNE 搜索排名与 AI 引用", "", f"多伦多核对时间 {data['checked_at']}。站点 energydune.com。",
             "平均位置按各平台实际曝光统计。空白或缺行无法判定排名。", "",
             "## Google Search Console", "",
             f"搜索表现 API 数据{_status(google)}。请求时段为太平洋时间 {window['start']} 至 {window['end']}，"
             f"对比 {prior['start']} 至 {prior['end']}。"]
    if google["status"] in ("ok", "partial"):
        lines += ["", "| 市场 | 搜索词 | 曝光 | 点击 | 平均位置 | 上期平均位置 |",
                  "| --- | --- | ---: | ---: | ---: | ---: |"]
        for row in google["queries"]:
            cur, prev = row["current"], row["previous"]
            imp, clicks = (f"{cur['impressions']:g}", f"{cur['clicks']:g}") if cur["status"] == "ok" else ("—", "—")
            lines.append(f"| {row['country']} | {row['query']} | {imp} | {clicks} | {_position(cur)} | {_position(prev)} |")
    strategy = data.get("google_strategy", {"status": "not_connected"})
    lines += ["", "### 扩展词库 · Google Web 美加词与市场组合", ""]
    if strategy["status"] in ("ok", "partial"):
        window, prior = strategy["data_window"], strategy["comparison_window"]
        lines.append(f"太平洋时间 {window['start']} 至 {window['end']} 有 {strategy['current_matches']}"
                     f"/{strategy['tracked']} 项匹配记录，对比 {prior['start']} 至 {prior['end']} 的 "
                     f"{strategy['previous_matches']} 项。缺行未计零，原有 20 项不与词库相加。")
        if strategy["status"] == "partial":
            lines.append("分页不完整，仅列已读取的记录。")
        for row in strategy["queries"]:
            if row["current"]["status"] == "ok":
                lines.append(_line(row["country"] + " " + row["query"], row["current"]))
    else:
        lines.append("扩展词库未核实，本次没有可用的 OpenSEO 美加分词数据。")
    for export in data["google_exports"]:
        if export["status"] != "ok":
            lines.append(f"\n导出文件读取失败（{export['reason']}）。")
            continue
        lines += ["", f"用户指定的 DUNE 导出，{export['country']}，{export['start']} 至 {export['end']}。"
                  "ALL 表示全部地区。文件本身未独立验证站点。"]
        lines.extend(_line(q["query"], q) for q in export["queries"])
        if not export["queries"]:
            lines.append("导出中无目标词数据。")
    lines += ["", "## Bing 搜索", "", f"全地区热门查询{_status(bing)}。"]
    for snapshot in bing.get("snapshots", []):
        lines += ["", f"平台记录日期 {snapshot['date']}"]
        lines.extend(_line(term, row) for term, row in snapshot["queries"].items())
        if not snapshot["queries"]:
            lines.append("当期热门查询中无目标词数据。")
    lines += ["", "## AI 搜索曝光与引用", ""]
    for country, observations in google["generative_ai"].items():
        row = observations["current"]
        value = f"曝光 {row['impressions']:g}，点击 {row['clicks']:g}" if row["status"] == "ok" else _status(row)
        lines.append(f"- Google AI 搜索（{country}，同 Google API 时段）{value}。")
    if ai["status"] == "ok":
        coverage = "日期连续" if ai["complete"] else "日期有缺口，仅加总有记录的日期"
        lines.append(f"- Bing AI Performance 用户指定的站点导出，{ai['start']} 至 {ai['end']}，"
                     f"{ai['observed_days']} 天（{coverage}），合计引用 {ai['citations']} 次。")
    else:
        lines.append(f"- Bing AI Performance 引用统计{_status(ai)}。")
    lines += ["", "Google AI 曝光单独统计。Bing 引用合计涵盖多个产品，不能据此推断单个平台或具体回答。", ""]
    return "\n".join(lines)


def save(directory, name, text):
    """Publish a complete private file atomically, including on repeat runs."""
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory, delete=False) as tmp:
        tmp.write(text)
    os.replace(tmp.name, directory / name)


def write_report(directory, queries, now, *, gsc_exports=(), bing_ai=None, openseo_web=None):
    data = collect(queries, now, os.environ, gsc_exports=gsc_exports, bing_ai=bing_ai,
                   openseo_web=openseo_web)
    save(directory, "visibility.json", json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    save(directory, "visibility.md", render(data))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("private-reports"))
    parser.add_argument("--gsc-export", type=Path, action="append", default=[], help="DUNE Web performance CSV ZIP")
    parser.add_argument("--bing-ai", type=Path, help="DUNE Bing AI Performance daily totals CSV")
    parser.add_argument("--openseo-web", type=Path, nargs=2, metavar=("CURRENT", "PREVIOUS"),
                        help="Private DUNE OpenSEO final Web country/query JSON, adjacent PT weeks, newest first")
    args = parser.parse_args()
    if os.getenv("GITHUB_ACTIONS"):
        parser.error("Use a private runtime outside public GitHub Actions")
    if "daily-report" in args.output.resolve().parts:
        parser.error("Use a private directory outside daily-report")
    with (ROOT / "queries.csv").open(newline="", encoding="utf-8") as stream:
        queries = list(csv.DictReader(stream))
    write_report(args.output, queries, datetime.now(TORONTO), gsc_exports=args.gsc_export, bing_ai=args.bing_ai,
                 openseo_web=args.openseo_web)


if __name__ == "__main__":
    main()
