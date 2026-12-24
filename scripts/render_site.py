"""Render a public dashboard, searchable archive and source-backed daily report."""
import json
import re
from collections import Counter
from datetime import date
from html import escape

from workbench import build_index
from review_store import STATUS_LABELS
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


def bounded_summary(text, limit):
    """Keep complete sentences when an edition needs a shorter summary."""
    if len(text) <= limit:
        return text
    sentence_ends = [m.end() for m in re.finditer(r"[。！？!?]+[”’」』）】]*", text) if m.end() <= limit]
    return text[:sentence_ends[-1]].strip() if sentence_ends else ""


def report_summary(data):
    summary = data.get("executive_summary") or ""
    # Earlier editions used an exact 430-character slice.
    return (bounded_summary(summary, 429) or summary) if len(summary) == 430 else summary


def page(title, prefix, main, footer="", current="", issue=False):
    tools = f'<script defer src="{prefix}assets/simulator.js?v=5"></script>' if issue else ""
    nav = []
    for key, path, label in (("home", "index.html", "每日情报"), ("review", "review.html", "AI 自动审核"), ("workbench", "workbench.html", "产业情报工作台"), ("assistant", "assistant.html", "AI 研究助手"), ("costs", "costs.html", "系统与成本中心")):
        active = ' aria-current="page"' if key == current else ""
        nav.append(f'<a href="{prefix}{path}"{active}>{label}</a>')
    markup = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(title)}｜每日产业情报</title>
  <link rel="stylesheet" href="{prefix}assets/briefing.css?v=52">
  <link rel="stylesheet" href="{prefix}assets/workbench.css?v=52">
  <script defer src="{prefix}assets/briefing.js?v=52"></script>
  {tools}
</head>
<body>
<a class="skip-link" href="#main">跳到正文</a>
<header class="masthead">
  <div class="shell topline">
    <a class="brand" href="{prefix}index.html">Daily Intelligence</a>
    <nav aria-label="站点导航">
      {"".join(nav)}
      <button type="button" class="button" data-theme-toggle aria-pressed="false">深色模式</button>
    </nav>
  </div>
</header>
<main class="shell" id="main" tabindex="-1">{main}</main>
{f'<footer class="shell footer">{footer}</footer>' if footer else ''}
</body>
</html>
"""
    return "\n".join(line.rstrip() for line in markup.splitlines()) + "\n"


def page_heading(title, meta, summary=""):
    lead = f'<p class="lede">{e(summary)}</p>' if summary else ""
    return (
        '<div class="page-heading">'
        f'<p class="edition-meta">{meta}</p><h1>{e(title)}</h1>{lead}</div>'
    )


def issue_date(day):
    stamp = date.fromisoformat(day)
    return f'<time datetime="{day}">{stamp.year}年{stamp.month}月{stamp.day}日</time>'


def front_page(research):
    return (
        '<div class="front-page"><section id="brief" data-level="1">'
        '<div class="section-head"><h2 tabindex="-1">本期判断</h2></div>'
        f'{compact_thesis(research)}</section>{cover_figure()}</div>'
    )


def source_link(url, kind, title):
    text = "打开聚合线索" if kind == "聚合线索" else "打开信源"
    return (
        f'<a href="{e(url)}" target="_blank" rel="noopener noreferrer">'
        f'{text}<span class="visually-hidden">：{e(title)}（新窗口）</span>'
        '<span aria-hidden="true"> ↗</span></a>'
    )


def news_card(item):
    excerpt = f'<p><strong>信源摘要</strong> {e(item["summary"])}</p>' if item["summary"] else ""
    analysis = f'<p><strong>初筛研判（待复核）</strong> {e(item["analysis"])}</p>' if item["analysis"] else ""
    metrics = "".join(f"<li>{e(metric)}</li>" for metric in item["key_metrics"])
    risk = f'<p><strong>核验与风险</strong> {e(item["risk"])}</p>' if item.get("risk") else ""
    action = f'<p><strong>跟进</strong> {e(item["next_step"])}</p>' if item.get("next_step") else ""
    audit = STATUS_LABELS.get(item.get("review_status"), "待审核")
    judgment = f'<p><strong>GPT 审核判断</strong> {e(item["gpt_final_judgment"])}</p>' if item.get("review_status") == "passed" and item.get("gpt_final_judgment") else ""
    details = item.get("audit_details") or {}
    audit_meta = " · ".join(e(details[k]) for k in ("review_grade", "relevance", "reviewed_at") if details.get(k))
    audit_body = "".join(f"<p><strong>{label}</strong> {e(details[key])}</p>" for key,label in (
        ("summary","复核摘要"),("business_value","商业价值"),("project_lead","项目线索"),("next_steps","后续跟踪")
    ) if details.get(key))
    facts = "".join(f"<p><strong>核心事实</strong> {e(fact.get('claim',''))} · {e(fact.get('quote',''))}</p>" for fact in (details.get("facts") or []))
    audit_detail = f'<p class="muted">{audit_meta}</p>{audit_body}{facts}' if audit_meta else ""
    window = f"<span>{e(item['window'])}</span>" if item["window"] else ""
    return f"""
<article class="news-entry" id="{e(item['id'])}">
  <div class="meta"><span class="pill">{e(DOMAIN_LABELS[item['domain_id']])}</span>
    <span class="pill review-badge" data-review-status="{e(item.get('review_status', 'pending'))}">{e(audit)}</span>{window}<time datetime="{e(item['published_at'])}">{e(item['published_at'][:16].replace('T', ' '))}</time></div>
  <h3 tabindex="-1">{e(item['title'])}</h3>
  {excerpt}
  {f'<ul class="metrics">{metrics}</ul>' if metrics else ''}
  {analysis}{judgment}{audit_detail}{risk}{action}
  <div class="evidence">{e(item['source_name'])} · 信源 {e(item.get("source_grade", "待分级"))} · {e(item['source_kind'])} · {source_link(item['source_url'], item['source_kind'], item['title'])}</div>
</article>
"""


def opportunity_panel(opportunities):
    if not opportunities:
        return '<p class="status">本期暂无符合要求的项目线索。</p>'
    counts = Counter(row["tier_code"] for row in opportunities)
    controls = "".join(
        f'<button type="button" data-opportunity="{tier}" aria-pressed="{str(tier == "all").lower()}">{label} '
        f'({len(opportunities) if tier == "all" else counts[tier]})</button>'
        for tier, label in (("all", "全部"), ("A", "A 采购"), ("B", "B 建设"), ("C", "C 待跟踪"), ("D", "D 已失效"))
    )
    cards = []
    labels = {"region": "地区", "owner": "业主", "stage": "阶段", "budget": "金额或规模"}
    for row in opportunities:
        fields = "".join(f'<div><dt>{label}</dt><dd>{e(row[key])}</dd></div>' for key, label in labels.items())
        verification = {"verified":"已验证机会","invalid":"已失效项目"}.get(row.get("verification"), "待核验线索")
        fit = f'<p><strong>切入点</strong> {e(row["fit"])}</p>' if row["fit"] else ""
        cards.append(f"""
<article class="card" data-tier="{e(row['tier_code'])}">
  <div class="meta"><span class="pill">{e(row['tier'])}</span><span class="pill">{verification}</span></div>
  <h3>{e(row['project'])}</h3>
  <dl class="data-fields">{fields}</dl>
  {fit}
  <div class="evidence">{source_link(row['source'], row['source_kind'], row['project'])}</div>
</article>
""")
    return (f'<div class="controls" role="group" aria-label="筛选机会">{controls}</div>'
            + '<div class="opps">' + "".join(cards) + '</div>'
            + '<p class="status" id="opportunity-empty" role="status" hidden>当前等级暂无机会。</p>')


def render_report(data, settings):
    news = data["news_items"]
    sources = data.get("sources") or []
    research = data.get("research") or BASE_RESEARCH
    if data.get("gpt_final"):
        research = {**research, "finding": data["gpt_final"]["summary"]}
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
    reviews = data.get("evidence_reviews", [])
    if reviews:
        review_cards = "".join(
            f'<article class="card"><h3>{e(row["title"])}</h3>'
            f'<p>信源 {e(row["source_grade"])} · 证据 {e(row["review_grade"])} · {e(STATUS_LABELS.get(row.get("status"),"待审核"))}</p>'
            f'<p>DeepSeek：{e(row["deepseek_conclusion"])}</p>'
            f'<p>GPT：{e(row["gpt_review"] or "尚未复核")}</p>'
            f'<p>原文摘录：{e(row["quote"] or row["excerpt"] or "缺少正文")}</p>'
            f'<p>冲突：{e(row["conflicts"])}</p><p>{e(row["final_conclusion"])}</p>'
            f'<p>待办：{e(row["pending"])}</p>'
            + "".join(f'<p>独立信源：{source_link(other["url"], "信源直链", other["source_name"])} · {e(other["quote"])}</p>' for other in row.get("independent_sources", []))
            + '</article>' for row in reviews
        )
        sections.append(("evidence-review", "双模型证据审核", 2, review_cards))
    followups = "".join(
        f'<article class="card"><div class="meta">优先级 {e(row["priority"])}</div><h3>{e(row["target"])}</h3>'
        f'<p>{e(row["next_milestone"])}</p>{source_link(row["source_url"], "信源直链", row["target"]) if row.get("source_url") else ""}</article>' for row in data["follow_up_items"]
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
    jumps = '<a href="#brief">本期判断</a>' + "".join(
        f'<a href="#{section_id}">{title}</a>' for section_id, title, _, _ in sections
    )
    blocks = "".join(
        f'<section class="issue-section" id="{section_id}" data-level="{level}">'
        f'<div class="section-head"><h2 tabindex="-1">{title}</h2></div>{content}</section>'
        for section_id, title, level, content in sections
    )
    meta = f'{issue_date(data["report_date"])} · {e(data["weekday"])} · 第 {data["report_number"]} 期'
    status = e(data["verification_status"])
    if coverage:
        status += (
            f' · {coverage["feeds_ok"]}/{coverage["feeds_total"]} 路来源可用 · 收录 {len(news)} 条'
            f' · {coverage["fresh"]} 条在 {settings["lookback_hours_primary"]} 小时内'
        )
    summary = report_summary(data)
    lead = bounded_summary(summary, 145) or research["finding"]
    analysis = (
        f'<details class="edition-analysis"><summary>展开完整研判</summary><p>{e(summary)}</p></details>'
        if summary != lead else ""
    )
    toolbar = (
        '<div class="edition-toolbar">'
        '<details class="contents" open><summary>本期目录</summary>'
        f'<nav class="jumps" aria-label="本期目录">{jumps}</nav></details>'
        '<div class="controls reading" role="group" aria-label="阅读模式">'
        '<button type="button" data-mode="1" aria-pressed="false">摘要</button>'
        '<button type="button" data-mode="3" aria-pressed="true">全文</button></div></div>'
        '<p class="visually-hidden" id="reading-status" role="status"></p>'
    )
    actions = (
        '<div class="edition-actions">'
        '<a class="primary" href="#research" data-summary-label="查看全文并进入专题">阅读专题</a>'
        '<a class="button" href="#calculator" data-summary-label="查看全文并打开测算">打开测算</a>'
        '</div>'
    )
    exports = (
        '<div class="edition-exports"><a href="report.md">Markdown</a>'
        '<a href="sources.json">信源记录</a><button type="button" class="button" data-print>打印 / PDF</button></div>'
    )
    content = (
        f'{page_heading(data["headline"], meta, lead)}'
        f'<div class="issue-status"><span>{status}</span>{exports}</div>'
        f'<p class="status">{e("GPT 核心研判已生成" if data.get("gpt_final") else "GPT 最终研判待复核 · 初筛内容保留")} · <a href="../../review.html">自动审核中心</a></p>'
        f'{analysis}{actions}{toolbar}{front_page(research)}{blocks}'
    )
    return page(data["headline"], "../../", content,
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
                      f"{item['domain']} · {item['window']} · {STATUS_LABELS.get(item.get('review_status'), '待审核')} · [{item['source_name']}](<{item['source_url']}>)",
                      "", item["summary"], ""])
        lines.extend(f"- {metric}" for metric in item["key_metrics"])
        for key, label in (("analysis", "初筛研判"), ("gpt_final_judgment", "GPT 审核判断"), ("risk", "核验与风险"), ("next_step", "跟进")):
            if item.get(key):
                lines.extend(["", f"**{label}** {item[key]}", ""])
    if data["opportunities"]:
        lines.extend(["", "## 商业机会", ""])
    for row in data["opportunities"]:
        label = {"verified":"已验证机会","invalid":"已失效项目"}.get(row.get("verification"),"待核验线索")
        lines.append(f"- [{row['project']}](<{row['source']}>) · {label} · {row['tier']} · {row['stage']} · {row['budget']}。{row['fit']}")
    if data["follow_up_items"]:
        lines.extend(["", "## 后续跟踪", ""])
    for row in data["follow_up_items"]:
        lines.append(f"- {row['priority']} · {row['target']} · {row['next_milestone']}")
    return "\n".join(lines).rstrip() + "\n"


def archive_cards(entries, prefix, heading="h3"):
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
            f'<time datetime="{day}">{day}</time><{heading}><a href="{prefix}{day}/index.html">{e(title)}</a></{heading}>'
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

    build_index(base, entries)
    index_path = base / "reports/workbench.json"
    audit_index = json.loads(index_path.read_text()) if index_path.is_file() else {}
    day, latest = entries[0]
    href = f"reports/{day}/index.html"
    schedule, recovery = settings["daily_schedule_time"], settings["daily_recovery_time"]
    generation_time = latest.get("generated_at", "")
    published = generation_time.replace("T", " ")[:16] or day
    generation = latest.get("generation") or {}
    provider = {"gemini": "Gemini", "deepseek": "DeepSeek", "rss": "RSS 信源速览", "editorial": "编辑复核"}.get(generation.get("provider"), "")
    title = latest.get("headline") or "最新一期产业简报"
    meta = f'{issue_date(day)} · 第 {e(latest.get("report_number", "—"))} 期'
    news = latest.get("news_items") or []
    audit_by_url = {r.get("url"): r for r in audit_index.get("reviews", []) if r.get("date") == day}
    audit_rows = list(audit_by_url.values())
    audit_counts = Counter(r.get("status", "pending") for r in audit_rows)
    signals = []
    for key, label in DOMAIN_LABELS.items():
        item = next((row for row in news if domain_of(row) == key), None)
        if item:
            item_url = f'{href}#{e(item["id"])}' if item.get("domain_id") and item.get("id") else href
            signal = (
                f'<h3><a href="{item_url}">{e(item["title"])}</a></h3>'
                f'<p class="muted">{e(item.get("source_name", ""))} · {e(item.get("published_date", ""))}</p>'
            )
            status = audit_by_url.get(item.get("source_url"), {}).get("status", "pending")
            signals.append(f'<article class="card"><div class="meta"><span class="pill">{label}</span><span class="pill review-badge" data-review-status="{e(status)}">{e(STATUS_LABELS.get(status,"待审核"))}</span></div>{signal}</article>')
    kind = f" · {e(provider)}" if provider else ""
    research = latest.get("research") or BASE_RESEARCH
    lead = bounded_summary(report_summary(latest), 145) or research["finding"]
    finding = (latest.get("gpt_final") or {}).get("summary") or bounded_summary(research["finding"], 105) or research["finding"]
    next_check = bounded_summary(research["next_check"], 100) or research["next_check"]
    cover = f"""
    <section class="cover" aria-labelledby="cover-title">
      <div class="cover-lead">
        <p class="edition-meta">{meta}</p>
        <h1 id="cover-title">{e(title)}</h1>
        <p class="lede">{e(lead)}</p>
      </div>
      <aside class="cover-judgment" aria-labelledby="cover-judgment-title">
        <h2 id="cover-judgment-title">{"GPT 核心研判" if latest.get("gpt_final") else "初步判断 · 待 GPT 复核"}</h2>
        <p>{e(finding)}</p>
        <p><a href="review.html">进入自动审核中心 →</a></p>
        <p class="cover-next"><strong>下一步核验</strong> {e(next_check)}</p>
      </aside>
      <div class="cover-actions">
        <a class="primary" href="{href}">阅读完整简报</a>
        <a class="secondary-action" href="workbench.html">情报工作台</a>
      </div>
    </section>
    """
    signals_section = (
        f'<section><div class="section-head"><h2>重点情报</h2>'
        f'<small>本期收录 {len(news)} 条 · 首页精选 {len(signals)} 条</small></div>'
        f'<div class="signal-grid">{"".join(signals)}</div></section>' if signals else ""
    )
    audit_section = (
        f'<section><div class="section-head"><h2>今日 GPT 自动审核</h2><a href="review.html">查看审核中心 →</a></div>'
        f'<div class="review-summary"><span>已审核 <strong>{sum(1 for r in audit_rows if r.get("reviewed_at") and r.get("status") in ("passed","warning","conflict"))}</strong></span>'
        f'<span>通过 <strong>{audit_counts["passed"]}</strong></span><span>待核验 <strong>{sum(audit_counts[k] for k in ("pending","warning","manual_review","processing","failed"))}</strong></span>'
        f'<span>模型分歧 <strong>{audit_counts["conflict"]}</strong></span></div></section>'
    )
    opportunities = latest.get("opportunities") or []
    policy = [row for row in news if any(word in row["title"] for word in ("政策","办法","通知","规定","意见","规则"))]
    policy_items = "".join(f'<li><a href="{href}#{e(row.get("id",""))}">{e(row["title"])}</a></li>' for row in policy[:4])
    opportunity_items = "".join(f'<li>{e(row.get("project",""))} · {e(row.get("tier","待核验"))}</li>' for row in opportunities[:4])
    policy_section = f'<section><div class="section-head"><h2>重要政策</h2></div>{f"<ul>{policy_items}</ul>" if policy_items else "<p>本期暂无收录的政策动态。</p>"}</section>'
    body = (
        f'{cover}<div class="status"><strong>简报生成</strong> {e(published)} 北京时间{kind}'
        f'<p data-edition="{day}" data-generated-at="{e(generation_time)}" data-schedule="{e(schedule)}" '
        f'data-recovery="{e(recovery)}" role="status">每日 {e(schedule)} 计划触发，{e(recovery)} 补跑。</p></div>'
        f'{policy_section}{signals_section}{audit_section}<section><div class="section-head"><h2>商业机会与企业追踪</h2><a href="workbench.html">查看历史项目与产业趋势 →</a></div>'
        f'{f"<ul>{opportunity_items}</ul>" if opportunity_items else "<p>本期暂无项目线索。</p>"}</section><section class="research-preview"><div class="section-head"><h2>专题图解</h2>'
        f'<a href="{href}{"#research" if latest.get("headline") else ""}">阅读全文中的专题</a></div>'
        f'{cover_figure()}</section>'
        f'<section><div class="section-head"><h2>近期简报</h2><a href="reports/index.html">全部 {len(entries)} 期 →</a></div>'
        f'{archive_cards(entries[:5], "reports/")}</section>'
    )
    footer = ('<a href="https://github.com/wangyinhao9162-a11y/daily-intelligence/actions">Actions 运行记录</a>'
              ' · <a href="reports/index.html">历史归档</a>')
    (base / "index.html").write_text(page("最新一期", "", body, footer, current="home"), encoding="utf-8")

    options = "".join(f'<option value="{key}">{label}</option>' for key, label in DOMAIN_LABELS.items())
    archive = (
        f'{page_heading("历史简报", f"共 {len(entries)} 期")}'
        '<form class="archive-toolbar" role="search" aria-label="检索历史简报">'
        '<label for="archive-search">关键词、企业或日期<input type="search" id="archive-search" name="q" '
        'placeholder="例：南网 台区 或 2026-12"></label>'
        '<label for="archive-domain">研究领域<select id="archive-domain" name="domain">'
        f'<option value="">全部领域</option>{options}</select></label>'
        '<button type="button" class="button" data-archive-reset disabled>清除筛选</button></form>'
        f'<p class="muted" id="archive-results" role="status">显示 {len(entries)} 期</p>'
        f'{archive_cards(entries, "", heading="h2")}'
    )
    footer = f'<a href="./{day}/index.html">查看最新一期 →</a>'
    (base / "reports/index.html").write_text(page("历史简报", "../", archive, footer, current="archive"), encoding="utf-8")
