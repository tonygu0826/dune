"""Recheck deployed, source-backed changes without claiming traffic effects."""
from __future__ import annotations

from actions import _internal_link


def _missing_links(page, target):
    required = target.get('required_links', [])
    if not required:
        return []
    actual = {_internal_link(page['url'], href) for href in page.get('links', [])}
    return [url for url in required if url not in actual]


def verify(site, records):
    pages = {page['url']: page for page in site.get('pages', [])}
    # Preserve earlier records and their required links. A later, explicit edit to a
    # snippet changes only the expected title and description for that same URL.
    revised = {t["url"]: t for r in records if r.get("revises_snippets") is True
               for t in r["targets"] if "title" in t and "description" in t}
    results = []
    for record in records:
        checks = []
        for target in record.get('targets', []):
            if update := revised.get(target["url"]):
                target = {**target, "title": update["title"], "description": update["description"]}
            page = pages.get(target['url'])
            if not page or page.get('status') != 200:
                status, reason = 'unknown', '本轮未取得该页面的正常响应，不能判断优化是否保留。'
            elif {'html-parse', 'page-content-type'} & {issue.get('code') for issue in page.get('issues', [])}:
                status, reason = 'unknown', '本轮没有有效 HTML 元数据观测，不能判断优化是否保留。'
            elif page.get('description') != target['description']:
                status, reason = 'failed', '当前页面的搜索摘要与已验证的优化版本不同，需要核对变更。'
            elif not all(page.get('description_variants', {}).get(channel) == [target['description']] for channel in ('meta', 'og', 'twitter', 'schema')):
                status, reason = 'failed', '搜索、社交或 WebPage 结构化摘要未保持一致。'
            elif page.get('canonical') != target['url'] or page.get('lang') != target['language']:
                status, reason = 'failed', '摘要存在，但页面 canonical 或语言与预期不符。'
            elif 'title' in target and page.get('title') != target['title']:
                status, reason = 'failed', '页面 title 与优化版本不符。'
            elif 'h1' in target and page.get('h1') != [target['h1']]:
                status, reason = 'failed', '页面未保留预期的唯一 H1 主标题。'
            elif missing := _missing_links(page, target):
                status, reason = 'failed', '页面缺少指向 ' + '、'.join(missing) + ' 的站内链接。'
            else:
                status, reason = 'passed', '本轮 HTML 的搜索／OG／Twitter／WebPage 摘要、canonical、语言及本页指定检查项均符合优化记录。'
            checks.append({'url': target['url'], 'status': status, 'reason': reason,
                           'description_characters': len(page['description']) if page and page.get('status') == 200 else None})
        status = 'failed' if any(item['status'] == 'failed' for item in checks) else 'unknown' if not checks or any(item['status'] == 'unknown' for item in checks) else 'passed'
        results.append({'id': record['id'], 'title': record['title'], 'published_at': record.get('published_at'),
                        'commit_url': record.get('commit_url'), 'status': status, 'checks': checks,
                        'deployment_checks': record.get('deployment_checks', {}),
                        'ranking_effect': 'not_measured', 'ai_citation_effect': 'not_measured'})
    return results
