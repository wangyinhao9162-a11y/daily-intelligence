"""Render a public dashboard, searchable archive and source-backed daily report."""
import json
from collections import Counter
from datetime import date
from html import escape

from research_sections import BASE_RESEARCH, compact_thesis, cover_figure, market_panel, research_panel, simulator

DOMAIN_LABELS = {
    "grid_digital": "电网数字化", "vpp_energy": "虚拟电厂与能源",
    "market": "A股与宏观", "ai_tech": "AI 与科技",
}
def e(value):
    return escape(str(value), quote=True)


def domain_of(item):
    if item.get("domain_id") in DOMAIN_LABELS:
        return item["domain_id"]
    label = item.get("domain", "")
    if any(term in label for term in ("综合能源", "虚拟电厂", "新型电力")):
        return "vpp_energy"
    if any(term in label for term in ("电网", "台区", "推演")):
        return "grid_digital"
    if any(term in label for term in ("A股", "宏观", "投资")):
        return "market"
    if any(term in label for term in ("AI", "科技", "开源")):
        return "ai_tech"
    return ""


def page(title, prefix, header, main, footer="", issue=False):
    tools = f'<script defer src="{prefix}assets/simulator.js"></script>' if issue else ""
    markup = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(title)}｜每日产业情报</title>
  <link rel="stylesheet" href="{prefix}assets/briefing.css?v=4.4">
  <script defer src="{prefix}assets/briefing.js?v=4.3"></script>
  {tools}
</head>
<body>
{header}
<main class="shell" id="main">{main}</main>
<footer class="shell footer">{footer}</footer>
</body>
</html>
"""
    return "\n".join(line.rstrip() for line in markup.splitlines()) + "\n"


def masthead(prefix, title, meta="", summary="", actions="", toolbar=""):
    summary_html = f"<p>{e(summary)}</p>" if summary else ""
    first, separator, rest = title.partition("，")
    heading = e(title)
    if separator and 0 < len(first) <= 10 and 0 < len(rest) <= 12:
        heading = f"<span>{e(first + separator)}</span><span>{e(rest)}</span>"
    return f"""
<header class="masthead">
  <div class="shell">
    <div class="topline">
      <a class="brand" href="{prefix}index.html">每日产业情报</a>
      <div class="edition-meta">{meta}</div>
      <nav aria-label="站点导航">
        <a href="{prefix}index.html">首页</a>
        <a href="{prefix}reports/index.html">历史归档</a>
        <button type="button" class="button" data-theme-toggle aria-pressed="false">深色</button>
      </nav>
    </div>
    {toolbar}
    <div class="hero">
      <h1>{heading}</h1>{summary_html}
      {f'<div class="actions">{actions}</div>' if actions else ''}
    </div>
  </div>
</header>
"""


def issue_date(day):
    stamp = date.fromisoformat(day)
    return f'<time datetime="{day}">{stamp.year}年{stamp.month}月{stamp.day}日</time>'


def front_page(research):
    return (
        '<div class="front-page"><section id="brief" data-level="1">'
        '<div class="section-head"><h2>本期判断</h2></div>'
        f'{compact_thesis(research)}</section>{cover_figure()}</div>'
    )


def source_link(url, kind):
    text = "打开聚合线索" if kind == "聚合线索" else "打开信源"
    return f'<a href="{e(url)}" target="_blank" rel="noopener noreferrer">{text} ↗</a>'


def news_card(item):
    excerpt = f'<p><strong>信源摘要</strong> {e(item["summary"])}</p>' if item["summary"] else ""
    analysis = f'<p><strong>业务研判</strong> {e(item["analysis"])}</p>' if item["analysis"] else ""
    metrics = "".join(f"<li>{e(metric)}</li>" for metric in item["key_metrics"])
    risk = f'<p><strong>核验与风险</strong> {e(item["risk"])}</p>' if item.get("risk") else ""
    action = f'<p><strong>跟进</strong> {e(item["next_step"])}</p>' if item.get("next_step") else ""
    window = f"<span>{e(item['window'])}</span>" if item["window"] else ""
    return f"""
<article class="news-entry" id="{e(item['id'])}">
  <div class="meta"><span class="pill">{e(DOMAIN_LABELS[item['domain_id']])}</span>
    {window}<time datetime="{e(item['published_at'])}">{e(item['published_at'][:16].replace('T', ' '))}</time></div>
  <h3>{e(item['title'])}</h3>
  {excerpt}
  {f'<ul class="metrics">{metrics}</ul>' if metrics else ''}
  {analysis}{risk}{action}
  <div class="evidence">{e(item['source_name'])} · {e(item['source_kind'])} · {source_link(item['source_url'], item['source_kind'])}</div>
</article>
"""


def opportunity_panel(opportunities):
    if not opportunities:
        return '<p class="status">本期暂无符合要求的项目线索。</p>'
    counts = Counter(row["tier_code"] for row in opportunities)
    controls = "".join(
        f'<button type="button" data-opportunity="{tier}" aria-pressed="{str(tier == "all").lower()}">{label} '
        f'({len(opportunities) if tier == "all" else counts[tier]})</button>'
        for tier, label in (("all", "全部"), ("A", "A 采购"), ("B", "B 建设"), ("C", "C 待跟踪"))
    )
    cards = []
    labels = {"region": "地区", "owner": "业主", "stage": "阶段", "budget": "金额或规模"}
    for row in opportunities:
        fields = "".join(f'<div><dt>{label}</dt><dd>{e(row[key])}</dd></div>' for key, label in labels.items())
        fit = f'<p><strong>切入点</strong> {e(row["fit"])}</p>' if row["fit"] else ""
        cards.append(f"""
<article class="card" data-tier="{e(row['tier_code'])}">
  <div class="meta"><span class="pill">{e(row['tier'])}</span></div>
  <h3>{e(row['project'])}</h3>
  <dl class="data-fields">{fields}</dl>
  {fit}
  <div class="evidence">{source_link(row['source'], row['source_kind'])}</div>
</article>
""")
    return (f'<div class="controls" role="group" aria-label="筛选机会">{controls}</div>'
            + '<div class="opps">' + "".join(cards) + '</div>'
            + '<p class="status" id="opportunity-empty" role="status" hidden>当前等级暂无机会。</p>')


def render_report(data, settings):
    news = data["news_items"]
    sources = data.get("sources") or []
    research = data.get("research") or BASE_RESEARCH
    coverage = data.get("coverage")
    news_content = ('<div class="news-grid">' + "".join(news_card(row) for row in news) + "</div>"
                    if news else '<p class="measure-note">新资讯待核验。本期先刊出独立研究与假设测算。</p>')
    sections = [
        ("market", "A 股收盘", 2, market_panel(data.get("market"), sources)),
        ("research", "电网一张图与计算推演", 2, research_panel(research, sources)),
        ("calculator", "商业测算", 2, simulator()),
        ("news", "情报与证据", 2, news_content),
        ("opportunities", "商业机会", 2, opportunity_panel(data["opportunities"])),
    ]
    followups = "".join(
        f'<article class="card"><div class="meta">优先级 {e(row["priority"])}</div><h3>{e(row["target"])}</h3>'
        f'<p>{e(row["next_milestone"])}</p>{source_link(row["source_url"], "信源直链") if row.get("source_url") else ""}</article>' for row in data["follow_up_items"]
    )
    sections.append(("follow-up", "待验证清单", 3, f'<div class="signal-grid">{followups}</div>' if followups
                     else '<p class="measure-note">本期暂无新增跟踪事项。</p>'))
    sources_html = "".join(
        f'<li><span>{e(source["source_kind"])} · {e(source["source_name"])}</span>'
        f'<a href="{e(source["url"])}" target="_blank" rel="noopener noreferrer">{e(source["title"])} ↗</a></li>'
        for source in sources
    )
    if sources_html:
        sections.append(("sources", "来源与口径", 3, f'<ul class="evidence-index">{sources_html}</ul>'))
    jumps = '<a href="#brief">本期判断</a>' + "".join(f'<a href="#{section_id}">{title}</a>' for section_id, title, _, _ in sections)
    blocks = "".join(
        f'<section class="issue-section" id="{section_id}" data-level="{level}">'
        f'<div class="section-head"><h2>{title}</h2></div>{content}</section>'
        for section_id, title, level, content in sections
    )
    actions = (
        '<a class="primary" href="#research">阅读专题 ↓</a>'
        '<a class="button" href="#calculator">打开测算</a>'
    )
    meta = f'{issue_date(data["report_date"])} · {e(data["weekday"])} · 第 {data["report_number"]} 期'
    status = e(data["verification_status"])
    if coverage:
        status += (
            f' · {coverage["feeds_ok"]}/{coverage["feeds_total"]} 路来源可用 · 收录 {len(news)} 条'
            f' · {coverage["fresh"]} 条在 {settings["lookback_hours_primary"]} 小时内'
        )
    toolbar = (
        f'<div class="edition-toolbar"><nav class="jumps" aria-label="本期目录">{jumps}</nav>'
        '<div class="controls reading" role="group" aria-label="阅读模式">'
        '<button type="button" data-mode="1" aria-pressed="false">速览</button>'
        '<button type="button" data-mode="2" aria-pressed="false">精华</button>'
        '<button type="button" data-mode="3" aria-pressed="true">全文</button></div></div>'
    )
    exports = (
        '<div class="edition-exports"><a href="report.md">Markdown</a>'
        '<a href="sources.json">信源记录</a><button type="button" class="button" data-print>打印 / PDF</button></div>'
    )
    content = f'<div class="issue-status"><span>{status}</span>{exports}</div>{front_page(research)}{blocks}'
    header = masthead("../../", data["headline"], meta, data["executive_summary"], actions, toolbar)
    return page(data["headline"], "../../", header, content,
                '<a href="report.json">简报 JSON</a> · <a href="../index.html">历史归档</a>', issue=True)


def render_markdown(data):
    lines = [
        f"# {data['headline']}", "",
        f"{data['cutoff_time']}（北京时间） · 第 {data['report_number']} 期 · {data['verification_status']}",
        "", data["executive_summary"], "", "## 核心情报", "",
    ]
    research = data.get("research") or BASE_RESEARCH
    market = data.get("market")
    if market:
        lines[5:5] = ["## A 股收盘", "", f"{market['date']} · {market['basis']}", "",
                      *[f"- {metric['name']} {metric['value']}（{metric['change']}）" for metric in market["metrics"]], ""]
    lines[5:5] = ["## 专项研究", "", f"**{research['title']}**", "", research["finding"], "",
                  f"- 适用对象：{research['buyer']}", f"- 可复用能力：{research['reuse']}", f"- 关键缺口：{research['gap']}",
                  f"- 待核验：{research['next_check']}", f"- 风险：{research['risk']}", ""]
    for item in data["news_items"]:
        lines.extend([f"### {item['title']}", "",
                      f"{item['domain']} · {item['window']} · [{item['source_name']}](<{item['source_url']}>)",
                      "", item["summary"], ""])
        lines.extend(f"- {metric}" for metric in item["key_metrics"])
        for key, label in (("analysis", "业务研判"), ("risk", "核验与风险"), ("next_step", "跟进")):
            if item.get(key):
                lines.extend(["", f"**{label}** {item[key]}", ""])
    if data["opportunities"]:
        lines.extend(["", "## 商业机会", ""])
    for row in data["opportunities"]:
        lines.append(f"- [{row['project']}](<{row['source']}>) · {row['tier']} · {row['stage']} · {row['budget']}。{row['fit']}")
    if data["follow_up_items"]:
        lines.extend(["", "## 后续跟踪", ""])
    for row in data["follow_up_items"]:
        lines.append(f"- {row['priority']} · {row['target']} · {row['next_milestone']}")
    return "\n".join(lines).rstrip() + "\n"


def archive_cards(entries, prefix):
    cards = []
    for day, report in entries:
        news = report.get("news_items") or []
        opportunities = report.get("opportunities") or []
        title = report.get("headline") or f"{day} 产业简报"
        domains = set(filter(None, map(domain_of, news)))
        keywords = [str(k) for k in report.get("keywords") or []]
        tokens = [day, title, report.get("executive_summary") or "", *keywords]
        tokens.extend(item.get("title", "") for item in news)
        tokens.extend(row.get("project", "") for row in opportunities)
        cards.append(
            f'<article class="archive-card" data-search="{e(" ".join(tokens).lower())}" data-domains="{e(" ".join(sorted(domains)))}">'
            f'<time datetime="{day}">{day}</time><h3><a href="{prefix}{day}/index.html">{e(title)}</a></h3>'
            f'<p class="muted">第 {e(report.get("report_number", "—"))} 期 · '
            f'{" / ".join(DOMAIN_LABELS[key] for key in DOMAIN_LABELS if key in domains) or "综合"}</p></article>'
        )
    return "".join(cards)


def rebuild_indexes(base, settings):
    entries = []
    for path in sorted((base / "reports").glob("*/report.json"), reverse=True):
        try:
            day = date.fromisoformat(path.parent.name).isoformat()
            report = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if day == path.parent.name and (path.parent / "index.html").is_file() and isinstance(report, dict):
            entries.append((day, report))
    if not entries:
        raise ValueError("没有可供归档的简报")

    day, latest = entries[0]
    href = f"reports/{day}/index.html"
    schedule, recovery = settings["daily_schedule_time"], settings["daily_recovery_time"]
    generation_time = latest.get("generated_at", "")
    published = generation_time.replace("T", " ")[:16] or day
    generation = latest.get("generation") or {}
    provider = {"gemini": "Gemini", "deepseek": "DeepSeek", "rss": "RSS 信源速览", "editorial": "编辑复核"}.get(generation.get("provider"), "")
    title = latest.get("headline") or "最新一期产业简报"
    meta = f'{issue_date(day)} · 第 {e(latest.get("report_number", "—"))} 期'
    actions = f'<a class="primary" href="{href}">阅读完整简报 →</a><a class="button" href="reports/index.html">检索历史</a>'
    news = latest.get("news_items") or []
    signals = []
    for key, label in DOMAIN_LABELS.items():
        item = next((row for row in news if domain_of(row) == key), {})
        signal = (f'<h3>{e(item.get("title", ""))}</h3><p class="muted">{e(item.get("source_name", ""))} · '
                  f'{e(item.get("published_date", ""))}</p>' if item else '<p class="muted">本期暂无入选线索</p>')
        signals.append(f'<article class="card"><div class="meta"><span class="pill">{label}</span></div>{signal}</article>')
    kind = f" · {e(provider)}" if provider else ""
    research = latest.get("research") or BASE_RESEARCH
    signals_section = (
        f'<section><div class="section-head"><h2>重点情报</h2><small>本期收录 {len(news)} 条</small></div>'
        f'<div class="signal-grid">{"".join(signals)}</div></section>' if news else ""
    )
    body = (
        f'<div class="status"><strong>简报生成</strong> {e(published)} 北京时间{kind}'
        f'<p data-edition="{day}" data-generated-at="{e(generation_time)}" data-schedule="{e(schedule)}" data-recovery="{e(recovery)}" role="status">每日 {e(schedule)} 计划触发，{e(recovery)} 补跑。</p></div>'
        f'{front_page(research)}'
        f'{signals_section}'
        f'<section><div class="section-head"><h2>近期简报</h2><a href="reports/index.html">全部 {len(entries)} 期 →</a></div>'
        f'{archive_cards(entries[:5], "reports/")}</section>'
    )
    footer = ('<a href="https://github.com/wangyinhao9162-a11y/daily-intelligence/actions">Actions 运行记录</a>'
              ' · <a href="reports/index.html">历史归档</a>')
    (base / "index.html").write_text(page("最新一期", "", masthead("", title, meta, latest.get("executive_summary", ""), actions),
                                         body, footer), encoding="utf-8")

    options = "".join(f'<option value="{key}">{label}</option>' for key, label in DOMAIN_LABELS.items())
    archive = (
        '<div class="archive-toolbar"><label>关键词、企业或日期<input type="search" id="archive-search" '
        'placeholder="例：南网 台区 或 2026-12"></label><label>研究领域<select id="archive-domain">'
        f'<option value="">全部领域</option>{options}</select></label></div>'
        f'<p class="muted" id="archive-results" role="status">显示 {len(entries)} 期</p>{archive_cards(entries, "")}'
    )
    head = masthead("../", "历史简报", f"共 {len(entries)} 期",
                    actions=f'<a class="primary" href="./{day}/index.html">查看最新一期 →</a>')
    (base / "reports/index.html").write_text(page("历史简报", "../", head, archive), encoding="utf-8")
