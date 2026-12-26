#!/usr/bin/env python3
"""Read-only daily DUNE observations; missing search data stays unmeasured."""
from __future__ import annotations

import argparse
import csv
import json
import os
from datetime import datetime
from pathlib import Path

import ai_access
import publication
import security_baseline
import service_health
import strategy_check
import buyer_focus
from audit import collect_site, compare
from actions import evaluate
from optimizations import verify as verify_optimizations
from schedule import ZONE, target

ROOT = Path(__file__).resolve().parent


def archive_kind(kind, summary):
    # Keep a diagnostic artifact when the collector could not observe the
    # site. It must not suppress recovery or replace a useful baseline.
    if kind == "daily" and (not summary["http_ok"] or summary["fallback_page_only"]):
        return "incomplete"
    return kind


def timing(kind, now, previous):
    result = {"kind": kind}
    if kind == "daily":
        result["trigger"] = os.environ.get("GITHUB_EVENT_NAME", "local")
        result["target"] = target(now).isoformat()
        result["delay_seconds"] = int((now - target(now)).total_seconds())
    if previous:
        try:
            prior = datetime.fromisoformat(previous["checked_at"])
            if prior.tzinfo is not None:
                difference = (now.date() - prior.astimezone(ZONE).date()).days
                result["intervening_dates"] = max(0, difference - 1)
        except (ValueError, TypeError, KeyError):
            pass
    return result


def measurement_status():
    return {
        "google": {"status": "not_measured", "reason": "公开检查不读取 Search Console。平均位置、曝光与点击单独采集。"},
        "bing": {"status": "not_measured", "reason": "公开检查不读取 Bing Webmaster Tools 的热门查询和平均位置。"},
        "ai": {"status": "not_measured", "reason": "公开检查只验证爬虫权限。AI 引用需单独核对平台记录或联网回答。",
               "platforms": ["ChatGPT Search", "Google AI Mode / Gemini", "Microsoft Copilot", "Perplexity"]},
    }


def safe_text(value):
    return str(value).replace("|", "\\|").replace("\n", " ").replace("\r", " ").replace("<", "&lt;").replace(">", "&gt;")


def render(data):
    site, delta, sources = data["technical"], data["changes"], data["search_sources"]
    summary = site["summary"]
    state = "发现需处理的问题" if summary["critical"] else "本次未发现技术阻断"
    checks = data.get("security") or {}
    if (checks.get("status") == "attention" or checks.get("regressions")
            or checks.get("publication", {}).get("status") == "attention"
            or "attention" in checks.get("services", {}).values()):
        state += "，网站安全或服务状态需优先核对"
    if data.get("strategy", {}).get("status") in {"attention", "partial", "unavailable"}:
        state += "，扩展词库或页面覆盖需核查"
    recorded = data.get("timing", {})
    schedule_note = ""
    if recorded.get("kind") == "daily":
        minutes, seconds = divmod(recorded["delay_seconds"], 60)
        hours, minutes = divmod(minutes, 60)
        gap = (f"{hours} 小时 " if hours else "") + f"{minutes} 分 {seconds} 秒"
        trigger = {"schedule": "定时采集", "workflow_dispatch": "按需补采"}.get(recorded.get("trigger"), "本地采集")
        schedule_note = f"多伦多时间 09:00 计划采集。本次为{trigger}，实际启动与计划相差 {gap}。"
    elif recorded.get("kind") == "test":
        schedule_note = "这是独立测试，未占用正式日报日期或更新比较基线。"
    coverage = f"站点地图无有效结果；仅完成 {summary['pages_checked']} 个页面的回退检查，不能判定全站状态" if summary.get("fallback_page_only") else f"预期 {summary['pages_expected']}，已检查 {summary['pages_checked']}，HTTP 成功 {summary['http_ok']}"
    lines = [
        f"# DUNE SEO / GEO 日报 · {data['report_date']}", "",
        f"网站：https://energydune.com/　｜　采集：{data['generated_at']}（多伦多）", "",
        *([schedule_note, ""] if schedule_note else []),
        f"**{state}。本公开报告只展示技术检查，搜索表现和 AI 引用在私有环境中核对。**", "",
        "美国 / 加拿大；英文 / 法文。报告只反映注明范围内的实际观测。", "",
        *buyer_focus.render(data.get("strategy")),
        "## 今日技术检查", "",
        "| 项目 | 观测 |", "| --- | --- |",
        f"| 站点地图页面 | {coverage} |",
        f"| 技术问题 | 严重 {summary['critical']}；警告 {summary['warning']}；信息 {summary['info']} |",
        "| 检查范围 | HTTP、robots、sitemap、静态正文、canonical、hreflang、JSON-LD、AI 搜索爬虫权限 |", "",
        *security_baseline.render(data.get("security")),
        *publication.render((data.get("security") or {}).get("publication")),
        *service_health.render((data.get("security") or {}).get("services")),
        *strategy_check.render(data.get("strategy")),
        "## 搜索与 AI 引用", "",
        "| 数据源 | 状态 |", "| --- | --- |",
    ]
    for label, key in [("Google", "google"), ("Bing", "bing"), ("AI 实际答案与引用", "ai")]:
        item = sources[key]
        lines.append(f"| {label} | {safe_text(item.get('reason', item['status']))} |")
    lines += ["", "没有数据不计为零，也不推断未收录、无排名或未被 AI 推荐。Search Console 平均位置与实时搜索结果位置不同；实际统计通常有延迟。", "", "## 与上次成功保存的快照比较", ""]
    if delta["baseline_available"]:
        for key, label in [("added_urls", "新增页面"), ("removed_urls", "移除页面"), ("changed_content", "正文变化"), ("changed_metadata", "标题／摘要等元数据变化"), ("new_issues", "新增问题"), ("resolved_issues", "已消失问题")]:
            lines.append(f"- {label}：{len(delta.get(key, []))}")
        lines.append("\n比较对象是可用的最近快照；报告注明基线日期，缺少某天时不称为严格昨日对比。")
        lines.append(f"基线采集时间：{safe_text(data.get('baseline_checked_at', '未知'))}")
        if recorded.get("intervening_dates"):
            lines.append(f"两次采集之间相隔 {recorded['intervening_dates']} 个完整的多伦多自然日，没有连续的逐日对比数据。")
    else:
        lines.append("首轮或历史快照不可用，已建立基线；本次不声称发生上升、下降或变化。")
    lines += ["", "## 爬虫访问权限", "", "| 爬虫或用途标记 | 允许 / 阻止 / 未知（URL 数） |", "| --- | --- |"]
    for bot, status in site.get("crawler_access", {}).items():
        lines.append(f"| {safe_text(bot)} | {len(status['allowed'])} / {len(status['blocked'])} / {len(status['unknown'])} |")
    lines += ai_access.render(site.get("ai_access"), delta)
    lines += ["", "## 建议与执行状态", ""]
    plan = data.get("action_plan", {"actions": [], "keyword_tests": [], "summary": {}})
    actions = plan["actions"]
    status_labels = {"tested_failure": "检查确认需处理", "not_verified": "本轮无法验证", "optimization_candidate": "有依据的优化候选", "candidate": "优化候选"}
    for action in actions[:30]:
        lines.append(f"- **{safe_text(status_labels.get(action['status'], action['status']))}** `{safe_text(action['code'])}` — {safe_text(action['url'])}")
        lines.append(f"  - 依据：{safe_text(action['evidence'])}")
        lines.append(f"  - 操作：{safe_text(action['action'])}")
        lines.append(f"  - 验证：{safe_text(action['probe'])}")
    if not actions:
        lines.append("原有技术检查未产生修复项。扩展词库的正文缺项、安全基线和数据源限制另列。")
    if len(actions) > 30:
        lines.append(f"其余 {len(actions)-30} 项详见同批 JSON。")
    optimizations = data.get("optimization_checks", [])
    if optimizations:
        lines += ["", "## 已实施优化与当前复测", "", "| 优化 | 本轮复测 | 证据 |", "| --- | --- | --- |"]
        labels = {"passed": "通过", "failed": "发现差异，需核对", "unknown": "本轮无法验证"}
        commit_notes = []
        for item in optimizations:
            checks = item['checks']
            passed = sum(check['status'] == 'passed' for check in checks)
            details = [f"{check['url']} {check['reason']}" for check in checks if check['status'] != 'passed']
            evidence = f"{passed}/{len(checks)} 页符合记录" if checks else "未提供验证目标"
            if details:
                evidence += "。" + " ".join(details)
            lines.append(f"| {safe_text(item['title'])} | {labels[item['status']]} | {safe_text(evidence)} |")
            if item.get("commit_url"):
                commit_notes.append(f"实施记录：[发布提交]({item['commit_url']})。")
        lines += [''] + commit_notes
        lines.append("\n复测通过只确认修改已在实际 HTML 生效。排名、流量和 AI 引用的变化需另行核对。")
    lines += ["", "## 原有 20 项关键词与市场基线", "",
              "优先词：`lubricants`、`lubrifiants`；采购词与品牌词分别记录。每次自动检验目标页、语言、canonical、noindex、爬虫权限和内部入口。主题词只作为线索，不强行插入整条搜索词。", "",
              "| 查询 | 目标页 | 站内检测 |", "| --- | --- | --- |"]
    labels = {"passed": "通过", "failed": "发现问题", "unknown": "无法判定"}
    for item in plan['keyword_tests']:
        lines.append(f"| {safe_text(item['query'])} | {safe_text(item['target_url'])} | {labels[item['on_site_status']]} |")
    lines += ["", "站内测试通过不等于搜索排名或 AI 推荐。每项检查的证据、失败原因和内部入口见 JSON。", "",
              "每日流程只读测试并生成处理建议；网站优化的发布与复测单独留存记录，不会自动编造产品事实或购买监测服务。", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("reports"))
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--kind", choices=("manual", "daily", "test"), default="manual")
    parser.add_argument("--expected-date", help="Toronto date selected by the workflow")
    parser.add_argument("--release-check", action="store_true", help="Compare live HTML against local public and source Git snapshots")
    parser.add_argument("--service-health", action="store_true", help="Also check fixed public DUNE health URLs")
    parser.add_argument("--private-metrics", action="store_true", help="Opt in to authorized APIs; private JSON is never included in the public report.")
    parser.add_argument("--private-output", type=Path)
    args = parser.parse_args()
    if args.private_metrics and os.getenv("GITHUB_ACTIONS"):
        parser.error("Private metrics require a private runtime outside public GitHub Actions")
    if args.private_metrics and not args.private_output:
        parser.error("--private-metrics requires --private-output outside the public report folder")
    if args.private_metrics and (args.output.resolve() == args.private_output.resolve() or args.output.resolve() in args.private_output.resolve().parents):
        parser.error("Private metrics must be outside the public report folder")
    previous = None
    prior_strategy = None
    if args.baseline and args.baseline.is_file() and args.baseline.stat().st_size <= 2_000_000:
        try:
            saved = json.loads(args.baseline.read_text())
            candidate = saved.get("technical", saved)
            if candidate.get("origin") == "https://energydune.com" and isinstance(candidate.get("pages"), list):
                previous = candidate
                prior_strategy = saved.get("strategy")
        except (ValueError, OSError, AttributeError, TypeError):
            pass
    now = datetime.now(ZONE)
    if args.expected_date and args.expected_date != now.date().isoformat():
        parser.error("Toronto date changed while queued. Do not backdate this observation.")
    if args.kind == "daily" and now < target(now):
        parser.error("Daily collection cannot start before 09:00 Toronto time")
    main_text = {}
    try:
        site = collect_site(main_text=main_text)
    except Exception:
        # Even an unexpected collector failure must leave a dated report.
        # Do not copy exceptions, proxy configuration or response bodies to logs.
        site = {
            "origin": "https://energydune.com", "checked_at": now.isoformat(),
            "scope": "Collection failed; no website or search health conclusion is available",
            "resources": {}, "pages": [], "crawler_access": {},
            "issues": [{"code": "collector-failed", "severity": "critical", "message": "公开页面采集未完成；本轮状态未知，需检查任务运行。"}],
            "summary": {"pages_expected": 0, "pages_checked": 0, "http_ok": 0, "critical": 1, "warning": 0, "info": 0,
                        "healthy": False, "sitemap_valid": False, "fallback_page_only": True},
        }
    with (ROOT / "queries.csv").open(newline="", encoding="utf-8") as stream:
        queries = list(csv.DictReader(stream))
    data = {
        "version": 1, "report_date": now.date().isoformat(), "generated_at": now.isoformat(),
        "timezone": "America/Toronto", "technical": site,
        "changes": compare(previous, site), "baseline_checked_at": previous.get("checked_at") if previous else None,
        "security": security_baseline.summarize(site, previous),
        "search_sources": measurement_status(), "queries": queries,
        "action_plan": evaluate(site, queries),
        "optimization_checks": verify_optimizations(site, json.loads((ROOT / 'optimization-log.json').read_text()) if (ROOT / 'optimization-log.json').exists() else []),
        "timing": timing(args.kind, now, previous),
        "delivery": {"daily_generation": "GitHub Actions" if os.getenv("GITHUB_ACTIONS") else "local",
                     "automatic_codex_delivery": "external_task" if args.kind == "daily" else "not_requested"},
    }
    try:
        data["strategy"] = strategy_check.assess(site, main_text, now.date(), prior_strategy)
    except (ValueError, KeyError, TypeError, AttributeError, OSError, csv.Error):
        # A damaged plan or baseline must not take down the daily delivery.
        data["strategy"] = {"status": "unavailable"}
    if args.release_check:
        data["security"]["publication"] = publication.inspect(site, previous)
    if args.service_health:
        data["security"]["services"] = service_health.collect()
    for result in data['optimization_checks']:
        for check in result['checks']:
            if check['status'] == 'passed':
                continue
            data['action_plan']['actions'].append({
                'id': result['id'] + ':' + check['url'], 'code': 'optimization-recheck',
                'url': check['url'], 'priority': 'warning', 'evidence': check['reason'],
                'action': '核对已实施优化与当前版本的差异；有意更新时同步实施记录，异常变化时修复源模板后重新验证。',
                'probe': '对照优化记录复查 HTML 标题、H1、内链、各渠道摘要、规范网址和语言。',
                'status': 'tested_failure' if check['status'] == 'failed' else 'not_verified',
                'requires_change': check['status'] == 'failed',
            })
    data['action_plan']['summary']['actions'] = len(data['action_plan']['actions'])
    if args.private_metrics:
        from sources import collect_sources
        from visibility import save, write_report
        private = collect_sources(now=now)
        save(args.private_output, "search-metrics.json", json.dumps(private, ensure_ascii=False, indent=2) + "\n")
        write_report(args.private_output, queries, now)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "daily-result.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    markdown = render(data)
    (args.output / "daily-report.md").write_text(markdown)
    kind = archive_kind(args.kind, site["summary"])
    if os.environ.get("GITHUB_OUTPUT") and args.kind in ("daily", "test"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
            print(f"archive=dune-{kind}-report-{data['report_date']}", file=stream)
            print(f"save_baseline={str(kind == 'daily').lower()}", file=stream)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as stream:
            stream.write(markdown)
    print(f"Daily public report saved: {args.output / 'daily-report.md'}")
    print(f"Technical observations: {site['summary']['pages_checked']} pages; critical={site['summary']['critical']}, warning={site['summary']['warning']}. Search/AI data is not inferred.")
    failed = (kind == "incomplete" or data["strategy"]["status"] in {"attention", "unavailable"}
              or site["summary"]["critical"] or data['action_plan']['summary'].get('failed', 0)
              or any(item['status'] == 'failed' for item in data['optimization_checks']))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
