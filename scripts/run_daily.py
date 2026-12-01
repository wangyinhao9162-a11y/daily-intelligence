#!/usr/bin/env python3
"""
每日投资·科技·能源产业情报研究系统 V4.1 - 自动化执行入口
功能：
1. 抓取四大领域实时 RSS/公开新闻候选，并调用 DeepSeek（或回退 Gemini）分析筛选
2. 保存 report.json / report.md 并归档至 data/intelligence.db
3. 自动生成交互式网页报告 reports/YYYY-MM-DD/index.html
4. 自动更新历史归档页 reports/index.html 与首页跳转 index.html
"""
import hashlib
import html
import json
import os
import re
import shutil
import sqlite3
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "intelligence.db"
TZ_SH = timezone(timedelta(hours=8))

WEEKDAYS_ZH = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]

DOMAIN_TAG_MAP = {
    "虚拟电厂": "虚拟电厂",
    "综合能源": "虚拟电厂",
    "新型电力": "虚拟电厂",
    "电网": "电网",
    "台区": "电网",
    "配网": "电网",
    "A股": "A股",
    "宏观": "A股",
    "投资": "A股",
    "AI": "AI",
    "科技": "AI",
    "开源": "AI",
}


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS reports_meta (
            report_date TEXT PRIMARY KEY,
            report_number INTEGER NOT NULL,
            generated_at TEXT NOT NULL,
            verification_status TEXT NOT NULL,
            executive_summary TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS news_items (
            id TEXT PRIMARY KEY,
            report_date TEXT NOT NULL,
            domain TEXT NOT NULL,
            title TEXT NOT NULL,
            published_date TEXT NOT NULL,
            event_date TEXT NOT NULL,
            source_name TEXT NOT NULL,
            source_url TEXT NOT NULL,
            info_tag TEXT NOT NULL,
            summary TEXT NOT NULL,
            key_metrics_json TEXT NOT NULL,
            fingerprint TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS opportunities (
            id TEXT PRIMARY KEY,
            report_date TEXT NOT NULL,
            project TEXT NOT NULL,
            region TEXT NOT NULL,
            owner TEXT NOT NULL,
            stage TEXT NOT NULL,
            budget TEXT NOT NULL,
            tier TEXT NOT NULL,
            fit TEXT NOT NULL,
            source TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS follow_ups (
            id TEXT PRIMARY KEY,
            report_date TEXT NOT NULL,
            target TEXT NOT NULL,
            stage TEXT NOT NULL,
            next_milestone TEXT NOT NULL,
            priority TEXT NOT NULL
        );
        """
    )


def get_next_report_number(report_date: str) -> int:
    if not DB_PATH.exists():
        return 1
    with sqlite3.connect(DB_PATH) as conn:
        init_db(conn)
        row = conn.execute(
            "SELECT report_number FROM reports_meta WHERE report_date = ?",
            (report_date,),
        ).fetchone()
        if row:
            return int(row[0])
        max_row = conn.execute(
            "SELECT COALESCE(MAX(report_number), 0) FROM reports_meta"
        ).fetchone()
        return int(max_row[0]) + 1


def get_recent_titles(limit: int = 25) -> list[str]:
    if not DB_PATH.exists():
        return []
    with sqlite3.connect(DB_PATH) as conn:
        init_db(conn)
        rows = conn.execute(
            "SELECT title FROM news_items ORDER BY report_date DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [r[0] for r in rows]


def extract_json_payload(raw_text: str) -> dict[str, Any]:
    text = (raw_text or "").strip()
    if not text:
        raise ValueError("Gemini 返回内容为空")

    # 去除 markdown 代码块包裹
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1).strip()
    else:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start : end + 1]

    return json.loads(text)


def normalize_report_data(
    payload: dict[str, Any], now_sh: datetime, report_number: int
) -> dict[str, Any]:
    today_str = now_sh.strftime("%Y-%m-%d")
    weekday_str = WEEKDAYS_ZH[now_sh.weekday()]

    news_items = []
    for idx, item in enumerate(payload.get("news_items") or [], 1):
        news_items.append(
            {
                "id": f"{today_str}-N{idx:02d}",
                "domain": str(item.get("domain") or "综合产业"),
                "title": str(item.get("title") or f"产业情报 {idx}"),
                "published_date": str(item.get("published_date") or today_str),
                "event_date": str(item.get("event_date") or today_str),
                "source_name": str(item.get("source_name") or "公开信源"),
                "source_url": str(item.get("source_url") or "#"),
                "info_tag": str(item.get("info_tag") or "公开报道"),
                "summary": str(item.get("summary") or ""),
                "key_metrics": [str(m) for m in (item.get("key_metrics") or [])],
            }
        )

    opportunities = []
    for opp in payload.get("opportunities") or []:
        opportunities.append(
            {
                "project": str(opp.get("project") or ""),
                "region": str(opp.get("region") or "全国"),
                "owner": str(opp.get("owner") or "待披露"),
                "stage": str(opp.get("stage") or "跟踪中"),
                "budget": str(opp.get("budget") or "未披露"),
                "tier": str(opp.get("tier") or "C类：潜在商业机会"),
                "fit": str(opp.get("fit") or ""),
                "source": str(opp.get("source") or "#"),
            }
        )

    follow_ups = []
    for fu in payload.get("follow_up_items") or []:
        follow_ups.append(
            {
                "target": str(fu.get("target") or ""),
                "stage": str(fu.get("stage") or "持续跟踪"),
                "next_milestone": str(fu.get("next_milestone") or ""),
                "priority": str(fu.get("priority") or "中"),
            }
        )

    return {
        "report_date": today_str,
        "weekday": weekday_str,
        "generated_at": now_sh.isoformat(timespec="seconds"),
        "cutoff_time": f"{now_sh.strftime('%Y-%m-%d %H:%M')} (Asia/Shanghai)",
        "timezone": "Asia/Shanghai",
        "report_number": report_number,
        "headline": str(
            payload.get("headline")
            or f"第{report_number}期｜{today_str} 产业情报与商业机会简报"
        ),
        "verification_status": str(
            payload.get("verification_status")
            or f"已通过 Gemini 联网检索生成 {len(news_items)} 条核心情报"
        ),
        "executive_summary": str(payload.get("executive_summary") or ""),
        "keywords": [str(k) for k in (payload.get("keywords") or [])],
        "news_items": news_items,
        "opportunities": opportunities,
        "follow_up_items": follow_ups,
    }


def archive_to_db(data: dict[str, Any]) -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        init_db(conn)
        conn.execute(
            """
            INSERT OR REPLACE INTO reports_meta
            (report_date, report_number, generated_at, verification_status, executive_summary)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                data["report_date"],
                data["report_number"],
                data["generated_at"],
                data["verification_status"],
                data["executive_summary"],
            ),
        )
        for item in data["news_items"]:
            fp = hashlib.sha256(
                f"{item['source_url']}|{item['title']}".encode("utf-8")
            ).hexdigest()[:16]
            conn.execute(
                """
                INSERT OR REPLACE INTO news_items
                (id, report_date, domain, title, published_date, event_date, source_name,
                 source_url, info_tag, summary, key_metrics_json, fingerprint, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item["id"],
                    data["report_date"],
                    item["domain"],
                    item["title"],
                    item["published_date"],
                    item["event_date"],
                    item["source_name"],
                    item["source_url"],
                    item["info_tag"],
                    item["summary"],
                    json.dumps(item["key_metrics"], ensure_ascii=False),
                    fp,
                    data["generated_at"],
                ),
            )
        for idx, opp in enumerate(data["opportunities"], 1):
            opp_id = f"{data['report_date']}-OPP-{idx:02d}"
            conn.execute(
                """
                INSERT OR REPLACE INTO opportunities
                (id, report_date, project, region, owner, stage, budget, tier, fit, source)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    opp_id,
                    data["report_date"],
                    opp["project"],
                    opp["region"],
                    opp["owner"],
                    opp["stage"],
                    opp["budget"],
                    opp["tier"],
                    opp["fit"],
                    opp["source"],
                ),
            )
        for idx, fu in enumerate(data["follow_up_items"], 1):
            fu_id = f"{data['report_date']}-FU-{idx:02d}"
            conn.execute(
                """
                INSERT OR REPLACE INTO follow_ups
                (id, report_date, target, stage, next_milestone, priority)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    fu_id,
                    data["report_date"],
                    fu["target"],
                    fu["stage"],
                    fu["next_milestone"],
                    fu["priority"],
                ),
            )
        conn.commit()


def render_markdown(data: dict[str, Any]) -> str:
    lines = [
        f"# 每日投资·科技·能源简报 V4.1 第{data['report_number']}期 | {data['report_date']} ({data['weekday']})",
        "",
        f"- 生成时间：{data['cutoff_time']}",
        f"- 核验状态：{data['verification_status']}",
        "",
        "## 核心摘要",
        data["executive_summary"],
        "",
        "## 今日核心情报",
    ]
    for item in data["news_items"]:
        lines.extend(
            [
                f"### [{item['domain']}] {item['title']}",
                f"- 发布日期：{item['published_date']} | 来源：[{item['source_name']}]({item['source_url']}) | 标签：{item['info_tag']}",
                f"- 摘要：{item['summary']}",
            ]
        )
        if item["key_metrics"]:
            lines.append(f"- 关键指标：{'；'.join(item['key_metrics'])}")
        lines.append("")

    if data["opportunities"]:
        lines.append("## 商业与项目机会")
        for opp in data["opportunities"]:
            lines.append(
                f"- **{opp['project']}**（{opp['region']} | {opp['tier']} | 预算：{opp['budget']}）：{opp['fit']}（[来源]({opp['source']})）"
            )
        lines.append("")

    if data["follow_up_items"]:
        lines.append("## 持续跟踪事项")
        for fu in data["follow_up_items"]:
            lines.append(
                f"- **[{fu['priority']}] {fu['target']}**（{fu['stage']}）：{fu['next_milestone']}"
            )
        lines.append("")

    return "\n".join(lines)


def render_report_html(data: dict[str, Any]) -> str:
    esc = html.escape
    date_str = data["report_date"]
    num = data["report_number"]
    headline = data.get("headline") or f"第{num}期｜{date_str} 产业情报简报"

    # 统计领域分布用于 ECharts
    domain_counts: dict[str, int] = {}
    for item in data["news_items"]:
        d = item["domain"]
        domain_counts[d] = domain_counts.get(d, 0) + 1
    chart_labels = json.dumps(list(domain_counts.keys()), ensure_ascii=False)
    chart_values = json.dumps(list(domain_counts.values()), ensure_ascii=False)

    news_cards_html = []
    for item in data["news_items"]:
        metrics_html = "".join(
            f'<span class="metric-chip">{esc(m)}</span>' for m in item["key_metrics"]
        )
        news_cards_html.append(
            f"""
            <article class="card news-card">
              <div class="card-meta">
                <span class="badge">{esc(item['domain'])}</span>
                <span class="tag">{esc(item['info_tag'])}</span>
                <span class="muted">{esc(item['published_date'])} · {esc(item['source_name'])}</span>
              </div>
              <h3>{esc(item['title'])}</h3>
              <p class="summary">{esc(item['summary'])}</p>
              <div class="metrics">{metrics_html}</div>
              <div class="card-foot">
                <a href="{esc(item['source_url'])}" target="_blank" rel="noopener noreferrer">查看原文信源 ↗</a>
              </div>
            </article>
            """
        )

    opp_rows_html = []
    for opp in data["opportunities"]:
        tier_short = "A类" if "A类" in opp["tier"] else ("B类" if "B类" in opp["tier"] else "C类")
        opp_rows_html.append(
            f"""
            <tr data-tier="{esc(tier_short)}">
              <td><strong>{esc(opp['project'])}</strong><div class="muted small">{esc(opp['owner'])}</div></td>
              <td>{esc(opp['region'])}</td>
              <td><span class="badge">{esc(opp['tier'])}</span></td>
              <td>{esc(opp['stage'])}</td>
              <td>{esc(opp['budget'])}</td>
              <td>{esc(opp['fit'])}</td>
              <td><a href="{esc(opp['source'])}" target="_blank" rel="noopener noreferrer">详情 ↗</a></td>
            </tr>
            """
        )

    fu_rows_html = []
    for fu in data["follow_up_items"]:
        fu_rows_html.append(
            f"""
            <tr>
              <td><span class="badge">{esc(fu['priority'])}</span></td>
              <td><strong>{esc(fu['target'])}</strong></td>
              <td>{esc(fu['stage'])}</td>
              <td>{esc(fu['next_milestone'])}</td>
            </tr>
            """
        )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>每日投资·科技·能源简报 V4.1 第{num}期 | {esc(date_str)}</title>
  <script src="./assets/echarts.min.js"></script>
  <style>
    :root {{
      --primary: #0D9488; --secondary: #16858D; --bg: #F8FAFC; --card: #FFFFFF;
      --text: #0F172A; --muted: #64748B; --border: #E2E8F0;
    }}
    html.dark {{
      --bg: #0B1120; --card: #111827; --text: #F1F5F9; --muted: #94A3B8; --border: #1E293B;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; font-family: "PingFang SC", "Microsoft YaHei", -apple-system, sans-serif;
      background: var(--bg); color: var(--text); line-height: 1.65; font-size: 15px;
    }}
    a {{ color: var(--primary); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    .topbar {{
      position: sticky; top: 0; z-index: 50; background: var(--card);
      border-bottom: 1px solid var(--border); padding: 12px 24px;
      display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
    }}
    .topbar-title {{ font-weight: 700; font-size: 16px; display: flex; align-items: center; gap: 10px; }}
    .dot {{ width: 10px; height: 10px; border-radius: 50%; background: var(--primary); display: inline-block; }}
    .actions {{ display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }}
    .btn {{
      border: 1px solid var(--border); background: var(--card); color: var(--text);
      padding: 6px 12px; border-radius: 8px; font-size: 13px; cursor: pointer;
    }}
    .btn:hover, .btn.active {{ border-color: var(--primary); color: var(--primary); }}
    .wrap {{ max-width: 1120px; margin: 0 auto; padding: 24px 20px 64px; }}
    .hero {{
      background: var(--card); border: 1px solid var(--border); border-radius: 14px;
      padding: 22px 24px; margin-bottom: 22px;
    }}
    .hero h1 {{ margin: 0 0 8px; font-size: 22px; }}
    .muted {{ color: var(--muted); }}
    .small {{ font-size: 12.5px; }}
    .sec-title {{ font-size: 19px; font-weight: 700; margin: 26px 0 12px; padding-bottom: 6px; border-bottom: 1px solid var(--border); }}
    .card {{
      background: var(--card); border: 1px solid var(--border); border-radius: 12px;
      padding: 18px 20px; margin-bottom: 14px;
    }}
    .card-meta {{ display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin-bottom: 8px; font-size: 12.5px; }}
    .badge {{
      display: inline-block; padding: 2px 8px; border-radius: 6px;
      background: rgba(13,148,136,0.12); color: var(--primary); font-weight: 600; font-size: 12px;
    }}
    .tag {{
      display: inline-block; padding: 2px 8px; border-radius: 6px;
      background: rgba(100,116,139,0.12); color: var(--muted); font-size: 12px;
    }}
    .news-card h3 {{ margin: 0 0 8px; font-size: 17px; }}
    .metrics {{ display: flex; gap: 8px; flex-wrap: wrap; margin: 10px 0; }}
    .metric-chip {{
      font-size: 12.5px; padding: 3px 9px; border-radius: 6px;
      border: 1px solid var(--border); background: var(--bg);
    }}
    .card-foot {{ margin-top: 8px; font-size: 13px; font-weight: 600; }}
    table {{ width: 100%; border-collapse: collapse; background: var(--card); border-radius: 12px; overflow: hidden; border: 1px solid var(--border); }}
    th, td {{ padding: 10px 12px; border-bottom: 1px solid var(--border); text-align: left; font-size: 13.5px; vertical-align: top; }}
    th {{ background: var(--bg); font-weight: 600; }}
    .filter-bar {{ display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; }}
    #domain-chart {{ width: 100%; height: 260px; }}
    @media (max-width: 720px) {{
      .wrap {{ padding: 16px 12px 48px; }}
      table, thead, tbody, th, td, tr {{ display: block; }}
      th {{ display: none; }}
      td {{ border-bottom: none; padding: 6px 12px; }}
      tr {{ border-bottom: 1px solid var(--border); padding: 8px 0; }}
    }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-title">
      <span class="dot"></span>
      <span>每日投资·科技·能源简报 V4.1 · 第{num}期（{esc(date_str)}）</span>
    </div>
    <div class="actions">
      <a class="btn" href="../index.html">📚 历史归档库</a>
      <button class="btn" onclick="document.documentElement.classList.toggle('dark')">🌓 深浅切换</button>
    </div>
  </header>

  <main class="wrap">
    <section class="hero">
      <div class="muted small">{esc(date_str)} {esc(data['weekday'])} · 生成时间 {esc(data['cutoff_time'])} · {esc(data['verification_status'])}</div>
      <h1>{esc(headline)}</h1>
      <p>{esc(data['executive_summary'])}</p>
    </section>

    <section class="card">
      <div class="sec-title" style="margin-top:0;">📊 本期情报领域分布</div>
      <div id="domain-chart"></div>
    </section>

    <section>
      <div class="sec-title">📰 核心产业情报（{len(data['news_items'])} 条）</div>
      {''.join(news_cards_html)}
    </section>

    <section>
      <div class="sec-title">💼 商业与项目机会（{len(data['opportunities'])} 项）</div>
      <div class="filter-bar">
        <button class="btn active" onclick="filterOpp('ALL', this)">全部</button>
        <button class="btn" onclick="filterOpp('A类', this)">A类：已确认采购</button>
        <button class="btn" onclick="filterOpp('B类', this)">B类：建设跟踪</button>
        <button class="btn" onclick="filterOpp('C类', this)">C类：潜在机会</button>
      </div>
      <table>
        <thead>
          <tr><th>项目 / 业主</th><th>地区</th><th>等级</th><th>阶段</th><th>预算</th><th>切入点</th><th>信源</th></tr>
        </thead>
        <tbody id="opp-tbody">
          {''.join(opp_rows_html) if opp_rows_html else '<tr><td colspan="7" class="muted">本期暂无新增机会条目。</td></tr>'}
        </tbody>
      </table>
    </section>

    <section>
      <div class="sec-title">📌 持续跟踪事项（{len(data['follow_up_items'])} 项）</div>
      <table>
        <thead>
          <tr><th>优先级</th><th>跟踪标的</th><th>当前阶段</th><th>下一关键节点</th></tr>
        </thead>
        <tbody>
          {''.join(fu_rows_html) if fu_rows_html else '<tr><td colspan="4" class="muted">本期暂无跟踪事项。</td></tr>'}
        </tbody>
      </table>
    </section>
  </main>

  <script>
    function filterOpp(tier, btn) {{
      document.querySelectorAll('.filter-bar .btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      document.querySelectorAll('#opp-tbody tr[data-tier]').forEach(tr => {{
        tr.style.display = (tier === 'ALL' || tr.dataset.tier === tier) ? '' : 'none';
      }});
    }}
    if (window.echarts) {{
      const chart = echarts.init(document.getElementById('domain-chart'));
      chart.setOption({{
        tooltip: {{ trigger: 'axis' }},
        grid: {{ left: 16, right: 20, top: 20, bottom: 30, containLabel: true }},
        xAxis: {{ type: 'category', data: {chart_labels}, axisLabel: {{ interval: 0, width: 120, overflow: 'truncate' }} }},
        yAxis: {{ type: 'value', minInterval: 1 }},
        series: [{{ type: 'bar', data: {chart_values}, itemStyle: {{ color: '#0D9488', borderRadius: [6, 6, 0, 0] }} }}]
      }});
      window.addEventListener('resize', () => chart.resize());
    }}
  </script>
</body>
</html>
"""


def extract_domain_tags(domains: list[str]) -> list[str]:
    tags: list[str] = []
    for d in domains:
        for key, tag in DOMAIN_TAG_MAP.items():
            if key in d and tag not in tags:
                tags.append(tag)
    return tags or ["综合"]


def rebuild_archive_and_root_index() -> str | None:
    reports_dir = BASE_DIR / "reports"
    entries = []
    for p in sorted(reports_dir.glob("*/report.json"), reverse=True):
        date_dir = p.parent.name
        try:
            rj = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        num = int(rj.get("report_number") or 1)
        headline = rj.get("headline")
        if not headline:
            first_title = (rj.get("news_items") or [{}])[0].get("title", "")
            headline = f"第{num}期｜{first_title}" if first_title else f"第{num}期｜{date_dir}"
        domains = extract_domain_tags([i.get("domain", "") for i in rj.get("news_items") or []])
        kw_list = rj.get("keywords") or [i.get("title", "") for i in rj.get("news_items") or []]
        entries.append(
            {
                "date": date_dir,
                "number": num,
                "title": headline,
                "domains": domains,
                "keywords": " ".join(str(k) for k in kw_list),
                "url": f"./{date_dir}/index.html",
            }
        )

    if not entries:
        return None

    latest = entries[0]
    entries_json = json.dumps(entries, ensure_ascii=False, indent=6)

    archive_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>历史简报归档 | 每日投资·科技·能源产业情报研究系统 V4.1</title>
  <style>
    :root {{ --primary: #0D9488; --bg: #F8FAFC; --card: #FFFFFF; --text: #0F172A; --muted: #64748B; --border: #E2E8F0; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: "PingFang SC", "Microsoft YaHei", sans-serif; background: var(--bg); color: var(--text); line-height: 1.6; padding: 28px 20px; }}
    .wrap {{ max-width: 1100px; margin: 0 auto; }}
    .head-row {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }}
    h1 {{ margin: 0 0 6px; font-size: 26px; }}
    .sub {{ color: var(--muted); font-size: 14px; margin-bottom: 20px; }}
    .toolbar {{ display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 18px; }}
    input, select {{ padding: 8px 12px; border: 1px solid var(--border); border-radius: 8px; background: var(--card); font-size: 14px; }}
    .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 18px; margin-bottom: 14px; }}
    .badge {{ display: inline-block; font-size: 12px; padding: 2px 8px; border-radius: 6px; background: rgba(13,148,136,0.1); color: var(--primary); font-weight: 600; }}
    a {{ color: var(--primary); font-weight: 600; text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="head-row">
      <h1>📚 每日投资·科技·能源产业情报研究系统｜历史归档库</h1>
      <a href="{html.escape(latest['url'])}">查看最新一期（{html.escape(latest['date'])} 第{latest['number']}期）→</a>
    </div>
    <div class="sub">共收录 {len(entries)} 期简报 · 支持按日期、研究领域、企业、项目与关键词检索</div>
    <div class="toolbar">
      <input type="text" id="q" placeholder="搜索关键词、企业、项目（如：虚拟电厂、台区、南网）..." oninput="render()" style="flex:1;min-width:240px;" />
      <select id="domain" onchange="render()">
        <option value="ALL">全部领域</option>
        <option value="虚拟电厂">虚拟电厂与综合能源</option>
        <option value="电网">电网一张图与数字化</option>
        <option value="A股">A股市场与宏观</option>
        <option value="AI">AI与开源生态</option>
      </select>
    </div>
    <div id="list"></div>
  </div>
  <script>
    const reports = {entries_json};
    function render() {{
      const q = document.getElementById('q').value.trim().toLowerCase();
      const d = document.getElementById('domain').value;
      const items = reports.filter(r => {{
        const matchD = d === 'ALL' || r.domains.includes(d);
        const matchQ = !q || (r.title + ' ' + r.keywords + ' ' + r.date).toLowerCase().includes(q);
        return matchD && matchQ;
      }});
      document.getElementById('list').innerHTML = items.length ? items.map(r => `
        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:6px;">
            <span class="badge">${{r.date}} · 第 ${{r.number}} 期</span>
            <a href="${{r.url}}">打开完整交互报告 →</a>
          </div>
          <div style="font-size:17px;font-weight:700;margin-bottom:6px;">${{r.title}}</div>
          <div style="font-size:13px;color:var(--muted);">关键词：${{r.keywords}}</div>
        </div>
      `).join('') : '<div class="card">未找到匹配的历史简报。</div>';
    }}
    render();
  </script>
</body>
</html>
"""
    (reports_dir / "index.html").write_text(archive_html, encoding="utf-8")

    root_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta http-equiv="refresh" content="0; url=./reports/{html.escape(latest['date'])}/index.html" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>每日投资·科技·能源产业情报研究系统 V4.1</title>
</head>
<body>
  <p>正在跳转至最新简报：<a href="./reports/{html.escape(latest['date'])}/index.html">{html.escape(latest['date'])} 第{latest['number']}期</a> ｜ <a href="./reports/index.html">历史归档库</a></p>
</body>
</html>
"""
    (BASE_DIR / "index.html").write_text(root_html, encoding="utf-8")
    return latest["date"]


def fetch_rss_candidates(max_per_feed: int = 8) -> list[dict[str, str]]:
    """抓取四大领域实时 RSS 新闻候选，供 DeepSeek 筛选总结。"""
    import requests

    feeds = [
        (
            "虚拟电厂、综合能源及新型电力系统",
            f"https://news.google.com/rss/search?q={quote('虚拟电厂 OR 综合能源 OR 分布式储能 OR 新型电力系统')}&hl=zh-CN&gl=CN&ceid=CN:zh-Hans",
        ),
        (
            "电网一张图、计算推演及电网数字化",
            f"https://news.google.com/rss/search?q={quote('国家电网 OR 南方电网 OR 配电网数字化 OR 台区储能')}&hl=zh-CN&gl=CN&ceid=CN:zh-Hans",
        ),
        (
            "A股市场、投资机会及宏观政策",
            f"https://news.google.com/rss/search?q={quote('A股 收盘 OR 科创50 OR 国家发改委 能源政策')}&hl=zh-CN&gl=CN&ceid=CN:zh-Hans",
        ),
        (
            "AI、科技、互联网及开源生态",
            f"https://news.google.com/rss/search?q={quote('人工智能 大模型 OR 开源 AI OR 算力')}&hl=zh-CN&gl=CN&ceid=CN:zh-Hans",
        ),
        ("AI、科技、互联网及开源生态", "https://36kr.com/feed"),
        ("AI、科技、互联网及开源生态", "https://hnrss.org/frontpage"),
    ]

    candidates: list[dict[str, str]] = []
    seen_titles: set[str] = set()
    headers = {"User-Agent": "Mozilla/5.0 (compatible; DailyIntelligenceBot/4.1)"}

    for domain_hint, url in feeds:
        try:
            resp = requests.get(url, headers=headers, timeout=12)
            resp.raise_for_status()
            root = ET.fromstring(resp.content)
            items = root.findall(".//item")[:max_per_feed]
            for it in items:
                title = (it.findtext("title") or "").strip()
                link = (it.findtext("link") or "").strip()
                pub_date = (it.findtext("pubDate") or "").strip()
                source_el = it.find("source")
                source_name = (
                    (source_el.text or "").strip()
                    if source_el is not None and source_el.text
                    else "公开RSS"
                )
                if not title or title in seen_titles:
                    continue
                seen_titles.add(title)
                candidates.append(
                    {
                        "domain_hint": domain_hint,
                        "title": title,
                        "link": link,
                        "pub_date": pub_date,
                        "source_name": source_name,
                    }
                )
        except Exception as exc:
            print(f"[RSS] 抓取失败 ({url[:60]}...): {exc}")
    return candidates


def call_deepseek(prompt: str, api_key: str, model_name: str) -> str:
    import requests

    endpoint = "https://api.deepseek.com/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    models_to_try = [model_name]
    if model_name != "deepseek-chat":
        models_to_try.append("deepseek-chat")

    last_error = None
    for m in models_to_try:
        payload = {
            "model": m,
            "messages": [
                {
                    "role": "system",
                    "content": "你是严谨的产业情报研究助手，严格只输出合法 JSON 对象，不输出任何多余解释。",
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }
        resp = requests.post(endpoint, headers=headers, json=payload, timeout=90)
        if resp.status_code == 200:
            data = resp.json()
            print(f"[DeepSeek] 使用模型 {m} 调用成功。")
            return data["choices"][0]["message"]["content"] or ""
        last_error = f"HTTP {resp.status_code}: {resp.text[:300]}"
        print(f"[DeepSeek] 模型 {m} 调用失败 ({last_error})")
        if resp.status_code in (400, 404) and "model" in resp.text.lower() and m != models_to_try[-1]:
            print(f"[DeepSeek] 自动回退至 {models_to_try[-1]}...")
            continue
        break

    raise RuntimeError(f"DeepSeek API 调用失败: {last_error}")


def call_gemini(prompt: str, api_key: str, model_name: str) -> str:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    resp = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())],
            temperature=0.2,
        ),
    )
    return resp.text or ""


def main() -> None:
    now_sh = datetime.now(TZ_SH)
    today_str = now_sh.strftime("%Y-%m-%d")
    deepseek_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()

    report_dir = BASE_DIR / "reports" / today_str
    report_dir.mkdir(parents=True, exist_ok=True)
    assets_dir = report_dir / "assets"
    assets_dir.mkdir(exist_ok=True)

    vendor_echarts = BASE_DIR / "templates" / "vendor" / "echarts.min.js"
    if vendor_echarts.exists() and not (assets_dir / "echarts.min.js").exists():
        shutil.copy2(vendor_echarts, assets_dir / "echarts.min.js")

    if not deepseek_key and not gemini_key:
        print(f"[{today_str}] DEEPSEEK_API_KEY 与 GEMINI_API_KEY 均未设置，跳过在线生成。")
        return

    report_number = get_next_report_number(today_str)
    recent_titles = get_recent_titles(25)

    candidates = fetch_rss_candidates() if deepseek_key else []
    candidates_block = ""
    if candidates:
        candidates_json = json.dumps(candidates[:32], ensure_ascii=False)
        candidates_block = (
            f"\n以下是今日实时抓取到的公开新闻候选（请优先从中筛选真实新闻并保留原始 source_url 与 source_name）：\n"
            f"{candidates_json}\n"
        )

    prompt = (
        f"今天是北京时间 {today_str}。请作为产业情报研究助手，精选最具研究价值的 5 条真实新闻，"
        f"均匀覆盖四大领域："
        f"1) 虚拟电厂、综合能源及新型电力系统；"
        f"2) 电网一张图、计算推演及电网数字化；"
        f"3) A股市场、投资机会及宏观政策；"
        f"4) AI、科技、互联网及开源生态。\n"
        f"避免与以下历史新闻重复：{recent_titles}。\n"
        f"{candidates_block}\n"
        f"严格只返回合法 JSON（不要附加任何解释文字），结构如下：\n"
        f'{{\n'
        f'  "headline": "第{report_number}期｜一句话概括今日核心信号",\n'
        f'  "executive_summary": "150字左右核心研究摘要",\n'
        f'  "keywords": ["关键词1", "关键词2", "关键词3", "关键词4", "关键词5"],\n'
        f'  "news_items": [\n'
        f'    {{\n'
        f'      "title": "新闻标题",\n'
        f'      "domain": "所属四大领域全称",\n'
        f'      "published_date": "YYYY-MM-DD",\n'
        f'      "event_date": "YYYY-MM-DD",\n'
        f'      "source_name": "来源媒体或官网",\n'
        f'      "source_url": "https://...",\n'
        f'      "info_tag": "正式政策/官方事实/企业披露/行业动态",\n'
        f'      "summary": "120字左右客观事实摘要",\n'
        f'      "key_metrics": ["指标1", "指标2"]\n'
        f'    }}\n'
        f'  ],\n'
        f'  "opportunities": [\n'
        f'    {{\n'
        f'      "project": "项目或机会名称",\n'
        f'      "region": "省市",\n'
        f'      "owner": "业主/牵头方",\n'
        f'      "stage": "公开招标/中标公示/政策试点/战略合作",\n'
        f'      "budget": "金额或规模",\n'
        f'      "tier": "A类：已确认采购机会 / B类：已确认建设 / C类：潜在商业机会",\n'
        f'      "fit": "与电网数字化/虚拟电厂业务的切入点",\n'
        f'      "source": "https://..."\n'
        f'    }}\n'
        f'  ],\n'
        f'  "follow_up_items": [\n'
        f'    {{\n'
        f'      "target": "跟踪标的",\n'
        f'      "stage": "当前阶段",\n'
        f'      "next_milestone": "下一观察节点",\n'
        f'      "priority": "高/中/低"\n'
        f'    }}\n'
        f'  ]\n'
        f'}}'
    )

    if deepseek_key:
        ds_model = os.environ.get("DEEPSEEK_MODEL", "deepseek-flash").strip() or "deepseek-flash"
        raw_text = call_deepseek(prompt, deepseek_key, ds_model)
    else:
        gm_model = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash").strip() or "gemini-3.8-flash"
        raw_text = call_gemini(prompt, gemini_key, gm_model)

    (report_dir / "raw_response.txt").write_text(raw_text, encoding="utf-8")

    payload = extract_json_payload(raw_text)
    report_data = normalize_report_data(payload, now_sh, report_number)

    (report_dir / "report.json").write_text(
        json.dumps(report_data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (report_dir / "report.md").write_text(render_markdown(report_data), encoding="utf-8")
    (report_dir / "index.html").write_text(render_report_html(report_data), encoding="utf-8")

    archive_to_db(report_data)
    latest_date = rebuild_archive_and_root_index()
    print(f"[{today_str}] 已完成第 {report_number} 期报告生成、归档及首页更新（最新：{latest_date}）。")


if __name__ == "__main__":
    main()
