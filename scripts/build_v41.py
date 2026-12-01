#!/usr/bin/env python3
"""Build V4.1+ interactive HTML report for workspace and self-contained preview artifact."""
from pathlib import Path

BASE = Path("/home/antigravity/daily-intelligence")
ECHARTS_JS = (BASE / "templates/vendor/echarts.min.js").read_text(encoding="utf-8")
VIZ_JS = (BASE / "templates/viz_components.js").read_text(encoding="utf-8")
OUT_WORKSPACE = BASE / "reports/2026-12-01/index.html"
OUT_ARTIFACT = Path(
    "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/"
    "a0ec2ef2-b62e-4568-ac10-0919beb15c24/daily_intelligence_2026-12-01.html"
)

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>每日投资·科技·能源简报 V4.1 第1期 | 2026-12-01</title>
  __ECHARTS_TAG__
  <script>__VIZ_LIB__</script>
  <style>
    :root {
      --primary: #0D9488;
      --secondary: #16858D;
      --grid-tech: #397B8D;
      --ai-tech: #6366A8;
      --mid: #526F85;
      --base: #64748B;
      --bg: #F8FAFC;
      --card: #FFFFFF;
      --text: #0F172A;
      --text-muted: #64748B;
      --border: #E2E8F0;
      --up: #DC2626;
      --down: #16A34A;
      --warn: #D97706;
      --danger: #DC2626;
      --sidebar-w: 236px;
    }
    html.dark {
      --bg: #0B1120;
      --card: #111827;
      --text: #F1F5F9;
      --text-muted: #94A3B8;
      --border: #1E293B;
    }
    * { box-sizing: border-box; }
    html { scroll-behavior: smooth; }
    body {
      margin: 0;
      font-family: "PingFang SC", "Microsoft YaHei", "Noto Sans SC", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.65;
      font-size: 15px;
      overflow-x: hidden;
    }
    a { color: var(--primary); text-decoration: none; }
    a:hover { text-decoration: underline; }

    /* Topbar */
    .topbar {
      position: sticky; top: 0; z-index: 50; background: var(--card);
      border-bottom: 1px solid var(--border); padding: 10px 20px;
      display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
    }
    .topbar-left { display: flex; align-items: center; gap: 10px; min-width: 0; }
    .brand-dot { width: 10px; height: 10px; border-radius: 50%; background: var(--primary); flex-shrink: 0; }
    .topbar-title { font-weight: 700; font-size: 15px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .topbar-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
    .mode-group { display: inline-flex; border: 1px solid var(--border); border-radius: 8px; overflow: hidden; }
    .mode-btn {
      border: none; background: var(--card); color: var(--text-muted); padding: 5px 10px;
      font-size: 12px; cursor: pointer; font-weight: 600; border-right: 1px solid var(--border);
    }
    .mode-btn:last-child { border-right: none; }
    .mode-btn.active { background: var(--primary); color: #fff; }
    .btn {
      border: 1px solid var(--border); background: var(--card); color: var(--text);
      padding: 6px 11px; border-radius: 8px; font-size: 13px; cursor: pointer;
      display: inline-flex; align-items: center; gap: 5px; transition: all 0.15s;
    }
    .btn:hover { border-color: var(--primary); color: var(--primary); }
    .btn-primary { background: var(--primary); color: #fff; border-color: var(--primary); }
    .btn-primary:hover { background: var(--secondary); color: #fff; }
    .menu-toggle { display: none; }

    /* Layout */
    .layout { display: flex; max-width: 1440px; margin: 0 auto; }
    .sidebar {
      width: var(--sidebar-w); flex-shrink: 0; position: sticky; top: 53px;
      height: calc(100vh - 53px); overflow-y: auto; padding: 20px 14px;
      border-right: 1px solid var(--border); background: var(--bg);
    }
    .nav-label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--text-muted); margin: 0 10px 10px; font-weight: 600; }
    .nav-link {
      display: flex; align-items: center; gap: 8px; padding: 7px 10px; border-radius: 8px;
      color: var(--text-muted); font-size: 13px; margin-bottom: 2px;
    }
    .nav-link:hover, .nav-link.active { background: rgba(13, 148, 136, 0.1); color: var(--primary); text-decoration: none; font-weight: 600; }
    .nav-num { font-size: 11px; opacity: 0.75; font-variant-numeric: tabular-nums; }
    .main { flex: 1; min-width: 0; padding: 24px 32px 64px; max-width: 1120px; }

    /* Collapsible Sections & Reading Modes */
    section { margin-bottom: 28px; scroll-margin-top: 72px; }
    .sec-head {
      display: flex; align-items: baseline; justify-content: space-between; gap: 12px;
      margin-bottom: 14px; padding-bottom: 8px; border-bottom: 1px solid var(--border); flex-wrap: wrap;
      cursor: pointer; user-select: none;
    }
    .sec-head:hover .sec-title { color: var(--primary); }
    .sec-title { font-size: 21px; font-weight: 700; margin: 0; display: flex; align-items: center; gap: 10px; transition: color 0.15s; }
    .sec-badge { font-size: 12px; font-weight: 600; color: var(--primary); background: rgba(13,148,136,0.1); padding: 2px 8px; border-radius: 999px; }
    .sec-sub { font-size: 12.5px; color: var(--text-muted); }
    .sec-caret { font-size: 13px; color: var(--text-muted); margin-left: 4px; }
    section.is-collapsed .sec-body { display: none; }
    section.is-collapsed { margin-bottom: 14px; }
    section.is-collapsed .sec-head { margin-bottom: 0; opacity: 0.85; }
    body.mode-3m .essence-hide { display: none !important; }

    .card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 20px; }

    /* Cover & Quick Jump */
    .cover-card {
      background: linear-gradient(135deg, rgba(13,148,136,0.09), rgba(57,123,141,0.05));
      border: 1px solid var(--border); border-radius: 14px; padding: 24px 28px;
    }
    .cover-kicker { font-size: 12px; font-weight: 600; color: var(--primary); letter-spacing: 0.06em; text-transform: uppercase; margin-bottom: 4px; }
    .cover-title { font-size: 30px; font-weight: 800; margin: 0 0 4px; letter-spacing: -0.02em; }
    .cover-en { font-size: 13.5px; color: var(--text-muted); margin: 0 0 16px; }
    .meta-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 10px; margin-bottom: 14px; }
    .meta-item { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 9px 12px; }
    .meta-k { font-size: 11.5px; color: var(--text-muted); }
    .meta-v { font-size: 13.5px; font-weight: 600; margin-top: 2px; }
    .quick-jumps { display: flex; gap: 8px; flex-wrap: wrap; }
    .jump-pill {
      font-size: 12.5px; font-weight: 600; padding: 5px 12px; border-radius: 999px;
      background: var(--card); border: 1px solid var(--border); color: var(--text);
    }
    .jump-pill:hover { border-color: var(--primary); color: var(--primary); text-decoration: none; }

    /* KPI Grid */
    .kpi-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
    .kpi-card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px 18px; display: flex; flex-direction: column; justify-content: space-between; }
    .kpi-name { font-size: 13px; color: var(--text-muted); font-weight: 500; }
    .kpi-val { font-size: 28px; font-weight: 800; margin: 6px 0 4px; font-variant-numeric: tabular-nums; line-height: 1.15; }
    .kpi-unit { font-size: 13px; font-weight: 500; color: var(--text-muted); margin-left: 4px; }
    .kpi-delta { font-size: 12px; font-weight: 600; margin-bottom: 6px; }
    .kpi-foot { font-size: 11px; color: var(--text-muted); border-top: 1px dashed var(--border); padding-top: 7px; }
    .up { color: var(--up); }
    .down { color: var(--down); }

    /* Grids & Charts */
    .two-col { display: grid; grid-template-columns: 1.15fr 1fr; gap: 16px; }
    .two-col-eq { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
    .two-col > *, .two-col-eq > *, .calc-grid > *, .opp-cards > *, .news-cols > * { min-width: 0; }
    .chart-box { width: 100%; height: 290px; }

    /* News Cards */
    .news-list { display: flex; flex-direction: column; gap: 18px; }
    .news-card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 20px 22px; border-left: 4px solid var(--primary); }
    .news-card.domain-grid { border-left-color: var(--grid-tech); }
    .news-card.domain-ai { border-left-color: var(--ai-tech); }
    .news-card.domain-mkt { border-left-color: var(--base); }
    .news-top { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; margin-bottom: 6px; }
    .news-domain { font-size: 12px; font-weight: 700; color: var(--grid-tech); }
    .domain-ai .news-domain { color: var(--ai-tech); }
    .tag { display: inline-block; font-size: 11.5px; font-weight: 600; padding: 2px 8px; border-radius: 6px; border: 1px solid var(--border); }
    .tag-policy { background: rgba(13,148,136,0.12); color: var(--primary); border-color: rgba(13,148,136,0.3); }
    .tag-fact { background: rgba(57,123,141,0.12); color: var(--grid-tech); border-color: rgba(57,123,141,0.3); }
    .tag-corp { background: rgba(99,102,168,0.12); color: var(--ai-tech); border-color: rgba(99,102,168,0.3); }
    .tag-analysis { background: rgba(217,119,6,0.12); color: var(--warn); border-color: rgba(217,119,6,0.3); }
    .news-title { font-size: 17.5px; font-weight: 700; margin: 4px 0 6px; line-height: 1.4; }
    .news-meta { font-size: 12px; color: var(--text-muted); margin-bottom: 10px; }
    .news-metrics { display: flex; flex-wrap: wrap; gap: 8px; margin: 10px 0; }
    .metric-pill { font-size: 12px; background: var(--bg); border: 1px solid var(--border); padding: 4px 10px; border-radius: 6px; }
    .news-cols { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; margin-top: 12px; }
    .sub-box { background: var(--bg); border: 1px solid var(--border); border-radius: 8px; padding: 12px; font-size: 13.5px; }
    .sub-box h4 { margin: 0 0 4px; font-size: 13px; color: var(--primary); }
    .risk-box { background: rgba(220,38,38,0.05); border-color: rgba(220,38,38,0.22); }
    .risk-box h4 { color: var(--danger); }
    details.deep-fold { margin-top: 10px; border: 1px dashed var(--border); border-radius: 8px; padding: 8px 12px; background: var(--bg); font-size: 13.5px; }
    details.deep-fold summary { cursor: pointer; font-weight: 600; color: var(--primary); font-size: 13px; }

    /* Diagrams */
    .diagram-card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 18px; margin-bottom: 16px; }
    .diagram-head { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 10px; }
    .diagram-title { font-size: 15.5px; font-weight: 700; margin: 0; }
    .svg-wrap { width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; text-align: center; }
    .svg-wrap svg { max-width: 100%; height: auto; }

    /* Tables & Lifecycle */
    .table-scroll { overflow-x: auto; }
    table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
    th, td { padding: 10px 12px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: top; }
    th { font-weight: 600; color: var(--text-muted); background: var(--bg); white-space: nowrap; }
    .num { text-align: right; font-variant-numeric: tabular-nums; }
    .pill-reuse { color: #0D9488; font-weight: 700; }
    .pill-adapt { color: #397B8D; font-weight: 700; }
    .pill-new { color: #D97706; font-weight: 700; }

    .opp-cards { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
    .opp-card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px; }
    .lc-bar { display: flex; justify-content: space-between; gap: 4px; margin: 10px 0 12px; padding: 8px; background: var(--bg); border-radius: 8px; overflow-x: auto; }
    .lc-step { display: flex; flex-direction: column; align-items: center; gap: 3px; min-width: 54px; font-size: 10.5px; color: var(--text-muted); }
    .lc-dot { width: 10px; height: 10px; border-radius: 50%; background: var(--border); }
    .lc-done .lc-dot { background: var(--primary); }
    .lc-done .lc-lbl { color: var(--primary); }
    .lc-curr .lc-dot { background: var(--warn); box-shadow: 0 0 0 3px rgba(217,119,6,0.22); }
    .lc-curr .lc-lbl { color: var(--warn); font-weight: 700; }

    /* Calculator */
    .calc-grid { display: grid; grid-template-columns: 0.98fr 1.22fr; gap: 20px; }
    .ctrl-row { margin-bottom: 10px; }
    .ctrl-top { display: flex; justify-content: space-between; align-items: center; font-size: 12.5px; margin-bottom: 2px; }
    .ctrl-inputs { display: flex; align-items: center; gap: 10px; }
    .ctrl-inputs input[type="range"] { flex: 1; accent-color: var(--primary); cursor: pointer; }
    .ctrl-inputs input[type="number"] {
      width: 88px; padding: 4px 8px; border: 1px solid var(--border); border-radius: 6px;
      background: var(--bg); color: var(--text); font-size: 13px; text-align: right;
    }
    .arb-toggle {
      display: flex; align-items: center; justify-content: space-between;
      padding: 8px 12px; margin: 12px 0 10px; border-radius: 8px;
      background: rgba(13,148,136,0.08); border: 1px solid rgba(13,148,136,0.25); font-size: 13px; font-weight: 600;
    }
    .calc-kpis { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; margin-bottom: 12px; }
    .calc-kpi { background: var(--bg); border: 1px solid var(--border); border-radius: 10px; padding: 10px 12px; }
    .calc-kpi.highlight { border-color: var(--primary); background: rgba(13,148,136,0.06); }
    .calc-kpi-val { font-size: 20px; font-weight: 800; font-variant-numeric: tabular-nums; margin-top: 2px; }
    .calc-kpi-sub { font-size: 11.5px; color: var(--text-muted); margin-top: 2px; }
    .formula-box { font-size: 12px; color: var(--text-muted); background: var(--bg); border: 1px solid var(--border); border-radius: 8px; padding: 12px; margin-top: 12px; }

    .modal { display: none; position: fixed; inset: 0; z-index: 100; background: rgba(15, 23, 42, 0.75); padding: 24px; align-items: center; justify-content: center; }
    .modal.open { display: flex; }
    .modal-body { background: var(--card); border-radius: 14px; max-width: 1100px; width: 100%; max-height: 90vh; overflow: auto; padding: 20px; }

    @media (max-width: 960px) {
      .kpi-grid, .calc-kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .two-col, .two-col-eq, .calc-grid, .news-cols, .opp-cards { grid-template-columns: 1fr; }
      .sidebar { position: fixed; left: -260px; top: 53px; z-index: 45; transition: left 0.2s; box-shadow: 4px 0 20px rgba(0,0,0,0.15); }
      .sidebar.open { left: 0; }
      .menu-toggle { display: inline-flex; }
      .main { padding: 18px 16px 48px; }
      .svg-arch-scroll svg { min-width: 680px; }
    }
    @media (max-width: 560px) {
      .kpi-grid, .calc-kpis { grid-template-columns: 1fr; }
      .cover-title { font-size: 23px; }
    }
    @media print {
      .topbar, .sidebar, .btn, .calc-actions, .filter-bar, .quick-jumps { display: none !important; }
      body { background: #fff !important; color: #000 !important; }
      .layout { display: block; }
      .main { max-width: 100%; padding: 0; }
      .card, .news-card, .diagram-card, .kpi-card, .opp-card { break-inside: avoid; border-color: #cbd5e1; }
      section.is-collapsed .sec-body { display: block !important; }
    }
  </style>
</head>
<body class="mode-15m">
  <header class="topbar">
    <div class="topbar-left">
      <button class="btn menu-toggle" onclick="toggleSidebar()" aria-label="切换导航">☰ 目录</button>
      <span class="brand-dot"></span>
      <span class="topbar-title">产业情报研究平台 V4.1 · 第1期 (2026-12-01)</span>
    </div>
    <div class="topbar-actions">
      <div class="mode-group" title="切换三级阅读体系">
        <button class="mode-btn" id="mode-30s" onclick="setReadMode('mode-30s', this)">30秒速览</button>
        <button class="mode-btn" id="mode-3m" onclick="setReadMode('mode-3m', this)">3分钟精华</button>
        <button class="mode-btn active" id="mode-15m" onclick="setReadMode('mode-15m', this)">15分钟深度</button>
      </div>
      <button class="btn" id="themeBtn" onclick="toggleTheme()">🌙 深色</button>
      <button class="btn" onclick="window.print()">🖨️ PDF</button>
    </div>
  </header>

  <div class="layout">
    <nav class="sidebar" id="sidebar">
      <div class="nav-label">研究导航目录</div>
      <a class="nav-link" href="#sec-01"><span class="nav-num">01</span>封面与总览入口</a>
      <a class="nav-link" href="#sec-02"><span class="nav-num">02</span>今日核心摘要</a>
      <a class="nav-link" href="#sec-03"><span class="nav-num">03</span>核心数据看板</a>
      <a class="nav-link" href="#sec-04"><span class="nav-num">04</span>市场行情速览</a>
      <a class="nav-link" href="#sec-05"><span class="nav-num">05</span>五条核心新闻</a>
      <a class="nav-link" href="#sec-06"><span class="nav-num">06</span>今日专项研究</a>
      <a class="nav-link" href="#sec-07"><span class="nav-num">07</span>交互式测算工作台</a>
      <a class="nav-link" href="#sec-08"><span class="nav-num">08</span>商业机会雷达</a>
      <a class="nav-link" href="#sec-09"><span class="nav-num">09</span>后续跟踪清单</a>
      <a class="nav-link" href="#sec-10"><span class="nav-num">10</span>今日综合研判</a>
      <a class="nav-link" href="#sec-11"><span class="nav-num">11</span>来源及质量记录</a>
    </nav>

    <main class="main">
      <!-- 01 封面 -->
      <section id="sec-01">
        <div class="cover-card">
          <div class="cover-kicker">Daily Intelligence System V4.1 · Issue #001</div>
          <h1 class="cover-title">每日投资·科技·能源简报</h1>
          <p class="cover-en">Daily Investment, Technology &amp; Energy Intelligence</p>
          <div class="meta-grid">
            <div class="meta-item"><div class="meta-k">报告日期</div><div class="meta-v">2026年12月1日（星期二）</div></div>
            <div class="meta-item"><div class="meta-k">数据截止</div><div class="meta-v">16:00 (Asia/Shanghai)</div></div>
            <div class="meta-item"><div class="meta-k">期数 / 核验</div><div class="meta-v">第 1 期｜5 条新闻 / 8 源</div></div>
            <div class="meta-item"><div class="meta-k">检索状态</div><div class="meta-v" style="color:var(--primary)">● 联网核验 · 本地零CDN渲染</div></div>
          </div>
          <div class="quick-jumps">
            <a class="jump-pill" href="#sec-05">📰 五条核心新闻</a>
            <a class="jump-pill" href="#sec-06">🔬 专项研究与架构图</a>
            <a class="jump-pill" href="#sec-07">🧮 VPP 经济性测算</a>
            <a class="jump-pill" href="#sec-08">📡 项目生命周期雷达</a>
          </div>
        </div>
      </section>

      <!-- 02 摘要 -->
      <section id="sec-02">
        <div class="sec-head" onclick="toggleSection('sec-02')">
          <h2 class="sec-title">02 今日核心摘要 <span class="sec-badge">30秒速览</span></h2>
          <span class="sec-caret">▾</span>
        </div>
        <div class="sec-body">
          <div class="card">
            <p style="margin:0 0 8px;"><strong>核心判断：</strong>国家发改委、国家能源局今日公开印发<strong>《虚拟电厂参与电力市场交易工作指引》（发改办能源〔2026〕814号）</strong>，叠加昨日国家能源局公布的<strong>93个“人工智能+”能源试点清单</strong>（南网数研院、中国电科院、南瑞及国网四川电力等深度参与），标志着虚拟电厂从“政策试点”迈向“常态化市场交易+AI调度赋能”。</p>
            <p style="margin:0;"><strong>风险与业务机会：</strong>12月1日A股缩量收跌（两市成交额缩量至 <strong>18,996 亿元</strong>，较前一日 -4,241 亿元，科创50跌3.54%），AI硬件高位兑现。工程端，安徽蚌埠<strong>2.56亿元</strong>光储充VPP EPCO与山东东阿<strong>750台区1.65亿元</strong>分布式储能招标落地，验证了<strong>“电网一张图台区拓扑 + 计算推演 + 运营平台”</strong>的复用切入机会。</p>
          </div>
        </div>
      </section>

      <!-- 03 KPI -->
      <section id="sec-03">
        <div class="sec-head" onclick="toggleSection('sec-03')">
          <h2 class="sec-title">03 核心数据看板</h2>
          <span class="sec-sub">统一数据源口径｜全部数字均来自已打开核验的原文 <span class="sec-caret">▾</span></span>
        </div>
        <div class="sec-body">
          <div class="kpi-grid">
            <div class="kpi-card"><div class="kpi-name">沪深两市成交额</div><div class="kpi-val">18,996<span class="kpi-unit">亿元</span></div><div class="kpi-delta down">较前一日 -4,241 亿元（缩量）</div><div class="kpi-foot">2026-12-01 收盘｜澎湃新闻 / 21财经</div></div>
            <div class="kpi-card"><div class="kpi-name">科创50指数</div><div class="kpi-val">1,371.68<span class="kpi-unit">点</span></div><div class="kpi-delta down">-3.54%（AI硬件回调）</div><div class="kpi-foot">2026-12-01 收盘｜21世纪经济报道</div></div>
            <div class="kpi-card"><div class="kpi-name">全国已投运VPP调节能力</div><div class="kpi-val">2,042.8<span class="kpi-unit">万kW</span></div><div class="kpi-delta up">同比 +62.7%（592个项目）</div><div class="kpi-foot">截至2026-06｜能源局报告(CNESA)</div></div>
            <div class="kpi-card"><div class="kpi-name">国家能源局“AI+能源”试点</div><div class="kpi-val">93<span class="kpi-unit">个项目</span></div><div class="kpi-delta" style="color:var(--primary)">含19项能源新业态（VPP占4项）</div><div class="kpi-foot">2026-11-30 发布｜CNESA清单</div></div>
            <div class="kpi-card"><div class="kpi-name">蚌埠光储充VPP EPCO报价</div><div class="kpi-val">2.56<span class="kpi-unit">亿元</span></div><div class="kpi-delta" style="color:var(--grid-tech)">含四大软件平台 + 5年运营期</div><div class="kpi-foot">2026-11-25 公示｜低碳网(第一候选人)</div></div>
            <div class="kpi-card"><div class="kpi-name">东阿750台区储能EPC单价</div><div class="kpi-val">0.79<span class="kpi-unit">元/Wh</span></div><div class="kpi-delta" style="color:var(--grid-tech)">100MW/208.8MWh 总投1.65亿</div><div class="kpi-foot">2026-11-26 招标｜低碳网(EPC口径)</div></div>
          </div>
        </div>
      </section>

      <!-- 04 行情 -->
      <section id="sec-04">
        <div class="sec-head" onclick="toggleSection('sec-04')">
          <h2 class="sec-title">04 市场行情速览</h2>
          <span class="sec-sub">A股红涨绿跌｜两市成交额 18,996 亿元（较前一日 -4,241 亿元） <span class="sec-caret">▾</span></span>
        </div>
        <div class="sec-body">
          <div class="two-col">
            <div class="card table-scroll">
              <table>
                <thead><tr><th>市场 / 指数</th><th class="num">收盘点位</th><th class="num">涨跌幅</th><th>交易日期</th></tr></thead>
                <tbody>
                  <tr><td>上证指数</td><td class="num">3,653.22</td><td class="num down">-0.58%</td><td>2026-12-01</td></tr>
                  <tr><td>深证成指</td><td class="num">11,001.46</td><td class="num down">-1.37%</td><td>2026-12-01</td></tr>
                  <tr><td>创业板指</td><td class="num">2,469.09</td><td class="num down">-2.88%</td><td>2026-12-01</td></tr>
                  <tr><td>科创50</td><td class="num">1,371.68</td><td class="num down">-3.54%</td><td>2026-12-01</td></tr>
                  <tr><td>道琼斯工业</td><td class="num">50,823.73</td><td class="num up">+0.10%</td><td>2026-11-30</td></tr>
                  <tr><td>标普500</td><td class="num">7,344.73</td><td class="num up">+0.65%</td><td>2026-11-30</td></tr>
                  <tr><td>纳斯达克</td><td class="num">24,479.21</td><td class="num up">+1.45%</td><td>2026-11-30</td></tr>
                </tbody>
              </table>
              <p style="font-size:12px;color:var(--text-muted);margin:10px 0 0;">盘面特征：两市成交额缩量至 18,996 亿元（1533家上涨、3903家下跌）。稀土永磁、房地产、煤炭走强；AI硬件及通信（中际旭创成交218.68亿、新易盛成交212.01亿）跌超7%领跌。</p>
            </div>
            <div class="card">
              <div style="font-size:13px;font-weight:600;margin-bottom:6px;">主要指数日涨跌幅对比（%）【真实数据统计图】</div>
              <div id="chart-market" class="chart-box"></div>
            </div>
          </div>
        </div>
      </section>

      <!-- 05 五条新闻 -->
      <section id="sec-05">
        <div class="sec-head" onclick="toggleSection('sec-05')">
          <h2 class="sec-title">05 五条核心新闻</h2>
          <span class="sec-sub">按新闻属性动态匹配政策传导图、试点分布图与资金流图 <span class="sec-caret">▾</span></span>
        </div>
        <div class="sec-body">
          <div class="news-list">
            <!-- N01 -->
            <article class="news-card">
              <div class="news-top"><span class="news-domain">领域四｜虚拟电厂、综合能源及新型电力系统（政策型）</span><span class="tag tag-policy">【正式政策】</span></div>
              <h3 class="news-title">01｜国家发改委、国家能源局印发《虚拟电厂参与电力市场交易工作指引》（发改办能源〔2026〕814号）</h3>
              <div class="news-meta">公开印发：2026-12-01（成文 2026-11-20）｜来源：国家发展和改革委员会官网</div>
              <p>国家发改委办公厅与国家能源局综合司正式公开印发《虚拟电厂参与电力市场交易工作指引》，面向全国各省发改/能源部门、国网、南网及北京/广州电力交易中心部署落实，推动虚拟电厂常态化、规模化参与全国统一电力市场。</p>
              <div class="svg-wrap essence-hide" id="svg-policy" style="margin:10px 0;">
                <svg viewBox="0 0 860 95" width="860" height="95" xmlns="http://www.w3.org/2000/svg" style="font-family: PingFang SC, sans-serif;">
                  <defs><marker id="pa" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#0D9488"/></marker></defs>
                  <rect x="8" y="14" width="146" height="58" rx="8" fill="#0D9488"/><text x="81" y="38" fill="#fff" font-size="12" font-weight="700" text-anchor="middle">814号文正式印发</text><text x="81" y="57" fill="#CCFBF1" font-size="10.5" text-anchor="middle">【已发生 · 国家层面】</text>
                  <line x1="156" y1="43" x2="178" y2="43" stroke="#0D9488" stroke-width="2" marker-end="url(#pa)"/>
                  <rect x="180" y="14" width="146" height="58" rx="8" fill="#16858D"/><text x="253" y="38" fill="#fff" font-size="12" font-weight="700" text-anchor="middle">省级交易细则衔接</text><text x="253" y="57" fill="#E0F2FE" font-size="10.5" text-anchor="middle">【已确认计划 · 交易中心】</text>
                  <line x1="328" y1="43" x2="350" y2="43" stroke="#0D9488" stroke-width="2" marker-end="url(#pa)"/>
                  <rect x="352" y="14" width="152" height="58" rx="8" fill="#397B8D"/><text x="428" y="38" fill="#fff" font-size="12" font-weight="700" text-anchor="middle">准入/校核/结算系统</text><text x="428" y="57" fill="#E2E8F0" font-size="10.5" text-anchor="middle">【潜在影响 · 软件采购】</text>
                  <line x1="506" y1="43" x2="528" y2="43" stroke="#0D9488" stroke-width="2" marker-end="url(#pa)" stroke-dasharray="4,3"/>
                  <rect x="530" y="14" width="152" height="58" rx="8" fill="#526F85"/><text x="606" y="38" fill="#fff" font-size="12" font-weight="700" text-anchor="middle">聚合商常态化报价</text><text x="606" y="57" fill="#E2E8F0" font-size="10.5" text-anchor="middle">【待验证 · 调用频次】</text>
                  <line x1="684" y1="43" x2="706" y2="43" stroke="#0D9488" stroke-width="2" marker-end="url(#pa)" stroke-dasharray="4,3"/>
                  <rect x="708" y="14" width="144" height="58" rx="8" fill="#64748B"/><text x="780" y="38" fill="#fff" font-size="12" font-weight="700" text-anchor="middle">真实结算分成收入</text><text x="780" y="57" fill="#E2E8F0" font-size="10.5" text-anchor="middle">【待验证 · 现金流】</text>
                </svg>
              </div>
              <div class="news-cols">
                <div class="sub-box"><h4>商业机会</h4>交易中心与电网侧需升级VPP注册准入、可调能力校核与基线结算软件，利好具备统一模型底座的电网软件商。</div>
                <div class="sub-box risk-box"><h4>风险提示</h4>附件PDF量化细则待拆解；签约容量不等于实际可调与结算收益。</div>
              </div>
              <p style="font-size:12.5px;margin:10px 0 0;">原始来源：<a href="https://www.ndrc.gov.cn/xxgk/zcfb/tz/202612/t20261201_1409184.html" target="_blank">国家发改委官网 ↗</a></p>
            </article>

            <!-- N02 -->
            <article class="news-card domain-grid">
              <div class="news-top"><span class="news-domain">领域三｜电网一张图、计算推演及电网数字化（技术型）</span><span class="tag tag-fact">【官方事实】</span></div>
              <h3 class="news-title">02｜国家能源局公布93个“人工智能+”能源试点项目清单，电网与VPP多时空协同成核心</h3>
              <div class="news-meta">发布日期：2026-11-30｜来源：CNESA（引述国家能源局综合司文件）</div>
              <div class="two-col" style="align-items:center;">
                <div>
                  <p style="margin-top:0;">清单共93个项目，其中19项为能源新业态试点，聚焦七大高价值场景。技术提供方包括南网数研院、南网科研院、中国电科院、南瑞、华为、朗新科技、阿里云等，场景方涵盖国网四川/江苏/湖北/冀北电力及深圳供电局。</p>
                  <div class="sub-box risk-box"><h4>风险提示</h4>试点清单入选不代表立即形成公开招标，需跟踪各省网后续技术规范书与预算节奏。</div>
                  <p style="font-size:12.5px;margin:8px 0 0;">原始来源：<a href="https://www.cnesa.org/policy/detail/?column_id=6&id=8857" target="_blank">CNESA 试点清单解读 ↗</a></p>
                </div>
                <div class="card essence-hide" style="padding:12px;">
                  <div style="font-size:12.5px;font-weight:600;margin-bottom:4px;">AI+能源试点项目场景分布（19项新业态，单位：个）【真实数据统计图】</div>
                  <div id="chart-pilots" style="width:100%;height:210px;"></div>
                </div>
              </div>
            </article>

            <!-- N03 -->
            <article class="news-card domain-grid">
              <div class="news-top"><span class="news-domain">领域三/四｜招投标与工程商业化落地（项目/商业型）</span><span class="tag tag-fact">【官方事实】</span></div>
              <h3 class="news-title">03｜安徽蚌埠2.56亿元光储充VPP EPCO候选人公示，山东东阿750台区800套储能EPC招标</h3>
              <div class="news-meta">发布日期：2026-11-30（公示/招标 11-25 至 11-27）｜来源：低碳网 / 世纪新能源网</div>
              <p>安徽蚌埠龙子湖区智慧能源VPP EPCO第一候选人报价25590.88万元（含29.49MWp光伏、34MW/67.86MWh储能、830座充电桩及四大平台+5年运营期）；山东聊城东阿县招标在750个公用配电台区部署800套125kW/261kWh储能（1.65亿元，约0.79元/Wh）。同期四川赛孚迅与四川能源新型能源集团签约VPP与绿电直连合作。</p>
              <details class="deep-fold essence-hide">
                <summary>展开查看：EPCO商业模式拆解（谁投资 / 谁建设 / 谁运营 / 谁付费）</summary>
                <p style="margin:8px 0 0;"><strong>投资与付费方：</strong>蚌埠市新图能源发展有限公司（国有资金全额出资）；<strong>建设与运营联合体：</strong>施工牵头方+AI平台方（中科类脑）+电力设计院；<strong>收入结构：</strong>一次性EPCO工程及软件建设款（限价3.31亿，设计费按光伏20元/kWp、储能10元/kWh、桩5元/kW计取）+ 5年运营期电力市场/充换电服务收益。</p>
              </details>
              <div class="news-cols">
                <div class="sub-box"><h4>电网业务切入点</h4>750个台区分布式储能直接产生“台区拓扑+防逆流+群控调度”软件需求。</div>
                <div class="sub-box risk-box"><h4>风险提示</h4>EPC总包单价（0.79元/Wh）不可直接对比纯设备采购价（0.565-0.595元/Wh）。</div>
              </div>
              <p style="font-size:12.5px;margin:10px 0 0;">原始来源：<a href="https://www.ditan.com/news/bidding/105731.html" target="_blank">低碳网 ↗</a> ｜ <a href="https://www.ne21.com/news/show-234837.html" target="_blank">四川VPP签约 ↗</a></p>
            </article>

            <!-- N04 -->
            <article class="news-card domain-mkt">
              <div class="news-top"><span class="news-domain">领域一｜A股市场与宏观政策（数据型）</span><span class="tag tag-fact">【官方事实】</span></div>
              <h3 class="news-title">04｜12月1日A股震荡收跌，两市成交额缩量至 18,996 亿元，AI硬件高位兑现</h3>
              <div class="news-meta">发布日期：2026-12-01 15:31—15:32｜来源：澎湃新闻、21世纪经济报道（双源交叉核验）</div>
              <div class="news-metrics">
                <span class="metric-pill">上证：3653.22 (-0.58%)</span><span class="metric-pill">科创50：1371.68 (-3.54%)</span>
                <span class="metric-pill">两市成交额：18,996 亿元 (-4,241 亿元)</span><span class="metric-pill">涨/跌家数：1533 / 3903</span>
              </div>
              <p>AI硬件、通信（中际旭创、新易盛等跌超7%）与传媒领跌；稀土永磁、房地产及煤炭逆势走强。两市成交额较前一日缩量4,241亿元至18,996亿元，投资需核实企业真实合同与现金流，不因题材概念追高。<a href="https://m.thepaper.cn/newsDetail_forward_34600368" target="_blank">澎湃原文 ↗</a> ｜ <a href="https://m.21jingji.com/article/20261201/herald/8c316ccfd9d68c7f3cba147d3d4fb923.html" target="_blank">21财经 ↗</a></p>
            </article>

            <!-- N05 -->
            <article class="news-card domain-ai">
              <div class="news-top"><span class="news-domain">领域二｜AI、科技与开源生态（产品型）</span><span class="tag tag-corp">【企业披露】</span></div>
              <h3 class="news-title">05｜AWS发布AI原生办公三件套Quick Suite（Rust引擎），Anthropic推迟预训练强化安全</h3>
              <div class="news-meta">发布日期：2026-12-01（事件 11-30）｜来源：钛媒体 Edge AI Daily</div>
              <p>AWS推出Quick Docs/Sheets/Slides（Pro $20/月，Enterprise $40/月），Sheets基于Rust引擎支持500+函数并直连AWS数据库自动更新；Anthropic将下一代模型预训练推迟至少6周，抽调超100人强化安全对齐；Claude Code已在58%受访企业生产使用。<a href="https://www.tmtpost.com/8223682.html" target="_blank">钛媒体原文 ↗</a></p>
            </article>
          </div>
        </div>
      </section>

      <!-- 06 今日专项研究 -->
      <section id="sec-06">
        <div class="sec-head" onclick="toggleSection('sec-06')">
          <h2 class="sec-title">06 今日专项研究 <span class="sec-badge">电网一张图 + 源网荷储与VPP演进</span></h2>
          <span class="sec-caret">▾</span>
        </div>
        <div class="sec-body">
          <div class="card" style="margin-bottom:16px;">
            <h3 style="margin:0 0 6px;font-size:17.5px;">主题：从“AI+能源”试点与发改委814号文，看“电网一张图+计算推演”向虚拟电厂与台区储能的复用路径</h3>
            <p style="margin:0;color:var(--text-muted);font-size:14px;">回答核心问题：<strong>谁需要？</strong>省电力交易中心（准入与校核）、地方平台公司/EPCO联合体（台区储能与VPP运营）。<strong>能否复用？</strong>现有GIS/CIM一张图与潮流推演可直接复用或轻度适配；交易申报与基线结算需新增研发，形成“软件建设+年度运维/分成”双轮收入。</p>
          </div>

          <div class="diagram-card">
            <div class="diagram-head">
              <div><h4 class="diagram-title">图1｜源网荷储协同与电网一张图数字孪生交互拓扑（区分电力流/数据流/控制流）</h4><span class="sec-sub">图类标注：【通用技术原理示意图与独立产品规划推演】（移动端支持横向平滑滚动）</span></div>
              <div><button class="btn" onclick="openSvgModal('svg-topo')">🔍 放大</button><button class="btn" onclick="downloadSvg('svg-topo', 'source-grid-load-storage.svg')">⬇ 导出SVG</button></div>
            </div>
            <div class="svg-wrap svg-arch-scroll" id="svg-topo">
              <svg viewBox="0 0 920 340" width="920" height="340" xmlns="http://www.w3.org/2000/svg" style="font-family: PingFang SC, sans-serif;">
                <defs>
                  <marker id="ar-elec" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#D97706"/></marker>
                  <marker id="ar-data" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#397B8D"/></marker>
                  <marker id="ar-ctrl" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 1 L10 5 L0 9 z" fill="#0D9488"/></marker>
                </defs>
                <rect x="290" y="20" width="340" height="52" rx="10" fill="#526F85"/>
                <text x="460" y="43" fill="#fff" font-size="14" font-weight="700" text-anchor="middle">网：主网 / 配电网 / 750个公用台区</text>
                <text x="460" y="61" fill="#E2E8F0" font-size="11.5" text-anchor="middle">实际物理电力汇集与配电网络</text>
                <rect x="30" y="130" width="190" height="70" rx="10" fill="#64748B"/>
                <text x="125" y="158" fill="#fff" font-size="13.5" font-weight="700" text-anchor="middle">源：分布式光伏/风电</text>
                <text x="125" y="180" fill="#E2E8F0" font-size="11" text-anchor="middle">屋顶光伏 / 绿电直连电源</text>
                <rect x="700" y="130" width="190" height="70" rx="10" fill="#64748B"/>
                <text x="795" y="158" fill="#fff" font-size="13.5" font-weight="700" text-anchor="middle">荷：可调节工业/充换电</text>
                <text x="795" y="180" fill="#E2E8F0" font-size="11" text-anchor="middle">数据中心 / 830座充电桩</text>
                <rect x="30" y="250" width="190" height="66" rx="10" fill="#397B8D"/>
                <text x="125" y="278" fill="#fff" font-size="13.5" font-weight="700" text-anchor="middle">储：台区储能 / 构网储能</text>
                <text x="125" y="298" fill="#E2E8F0" font-size="11" text-anchor="middle">125kW/261kWh台区单元等</text>
                <rect x="290" y="122" width="340" height="156" rx="12" fill="#0D9488"/>
                <text x="460" y="148" fill="#fff" font-size="15" font-weight="800" text-anchor="middle">中心：电网一张图 + 计算推演与VPP平台</text>
                <rect x="310" y="162" width="142" height="44" rx="6" fill="rgba(255,255,255,0.16)"/><text x="381" y="189" fill="#fff" font-size="12" text-anchor="middle">CIM/GIS统一模型</text>
                <rect x="468" y="162" width="142" height="44" rx="6" fill="rgba(255,255,255,0.16)"/><text x="539" y="189" fill="#fff" font-size="12" text-anchor="middle">承载力与潮流推演</text>
                <rect x="310" y="216" width="142" height="44" rx="6" fill="rgba(255,255,255,0.16)"/><text x="381" y="243" fill="#fff" font-size="12" text-anchor="middle">AI负荷与功率预测</text>
                <rect x="468" y="216" width="142" height="44" rx="6" fill="rgba(255,255,255,0.16)"/><text x="539" y="243" fill="#fff" font-size="12" text-anchor="middle">市场申报与清分结算</text>
                <line x1="125" y1="128" x2="286" y2="52" stroke="#D97706" stroke-width="2.2" marker-end="url(#ar-elec)"/>
                <line x1="634" y1="52" x2="795" y2="128" stroke="#D97706" stroke-width="2.2" marker-end="url(#ar-elec)"/>
                <line x1="125" y1="248" x2="125" y2="204" stroke="#D97706" stroke-width="2" marker-end="url(#ar-elec)"/>
                <line x1="420" y1="74" x2="420" y2="118" stroke="#397B8D" stroke-width="2" stroke-dasharray="5,3" marker-end="url(#ar-data)"/>
                <line x1="500" y1="120" x2="500" y2="76" stroke="#0D9488" stroke-width="2" marker-end="url(#ar-ctrl)"/>
                <line x1="224" y1="165" x2="286" y2="165" stroke="#397B8D" stroke-width="2" stroke-dasharray="5,3" marker-end="url(#ar-data)"/>
                <line x1="286" y1="265" x2="224" y2="278" stroke="#0D9488" stroke-width="2" marker-end="url(#ar-ctrl)"/>
                <line x1="696" y1="165" x2="634" y2="165" stroke="#397B8D" stroke-width="2" stroke-dasharray="5,3" marker-end="url(#ar-data)"/>
                <line x1="634" y1="192" x2="696" y2="192" stroke="#0D9488" stroke-width="2" marker-end="url(#ar-ctrl)"/>
                <rect x="290" y="294" width="340" height="32" rx="6" fill="rgba(100,116,139,0.08)"/>
                <line x1="306" y1="310" x2="334" y2="310" stroke="#D97706" stroke-width="2.5"/><text x="340" y="314" fill="#64748B" font-size="11.5">实际电力流</text>
                <line x1="418" y1="310" x2="446" y2="310" stroke="#397B8D" stroke-width="2" stroke-dasharray="4,3"/><text x="452" y="314" fill="#64748B" font-size="11.5">数据采集流</text>
                <line x1="528" y1="310" x2="556" y2="310" stroke="#0D9488" stroke-width="2.2"/><text x="562" y="314" fill="#64748B" font-size="11.5">控制指令流</text>
              </svg>
            </div>
          </div>

          <div class="two-col-eq">
            <div class="card table-scroll">
              <h4 style="margin:0 0 10px;font-size:15px;">技术能力复用热力矩阵【独立产品规划推演】</h4>
              <table>
                <thead><tr><th>技术能力</th><th>电网一张图</th><th>计算推演</th><th>虚拟电厂</th><th>构网储能</th></tr></thead>
                <tbody>
                  <tr><td>GIS / CIM建模</td><td class="pill-reuse">● 核心能力</td><td class="pill-reuse">● 直接复用</td><td class="pill-reuse">● 直接复用</td><td class="pill-adapt">◐ 轻度适配</td></tr>
                  <tr><td>潮流与承载力分析</td><td class="pill-reuse">● 直接复用</td><td class="pill-reuse">● 核心能力</td><td class="pill-adapt">◐ 防逆流校核</td><td class="pill-adapt">◐ 稳态校核</td></tr>
                  <tr><td>电磁/机电暂态仿真</td><td class="pill-adapt">◐ 部分接入</td><td class="pill-reuse">● 核心能力</td><td class="pill-adapt">○ 非重点</td><td class="pill-reuse">● 核心壁垒</td></tr>
                  <tr><td>交易申报与基线结算</td><td class="pill-new">○ 非重点</td><td class="pill-new">○ 非重点</td><td class="pill-new">▲ 新增研发</td><td class="pill-new">▲ 新增研发</td></tr>
                </tbody>
              </table>
            </div>
            <div class="card">
              <div style="font-size:14px;font-weight:700;margin-bottom:4px;">近期典型储能招标/中标折合单价对比（元/Wh）</div>
              <div style="font-size:11.5px;color:var(--text-muted);margin-bottom:6px;">【真实数据统计图】注意区分 EPC总包（含建安）与纯设备采购口径</div>
              <div id="chart-bidding" class="chart-box" style="height:230px;"></div>
            </div>
          </div>
        </div>
      </section>

      <!-- 07 交互式测算工作台 -->
      <section id="sec-07">
        <div class="sec-head" onclick="toggleSection('sec-07')">
          <h2 class="sec-title">07 交互式研究工具 <span class="sec-badge">虚拟电厂+台区储能经济性测算</span></h2>
          <span class="sec-sub">【假设测算】滑块与数字输入框双向精确同步 · 含峰谷套利开关 <span class="sec-caret">▾</span></span>
        </div>
        <div class="sec-body">
          <div class="card">
            <div class="calc-actions" style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:16px;">
              <button class="btn" id="sc-conservative" onclick="applyScenario('conservative')">保守情景</button>
              <button class="btn btn-primary" id="sc-base" onclick="applyScenario('base')">基准情景</button>
              <button class="btn" id="sc-optimistic" onclick="applyScenario('optimistic')">乐观情景</button>
              <button class="btn" id="sc-custom" disabled style="opacity:0.75">自定义</button>
              <button class="btn" onclick="applyScenario('base')">↺ 恢复默认</button>
              <button class="btn" onclick="exportCalc('json')">导出 JSON</button>
              <button class="btn" onclick="exportCalc('csv')">导出 CSV</button>
            </div>
            <div class="calc-grid">
              <div>
                <div id="calc-controls-vpp"></div>
                <label class="arb-toggle">
                  <span>⚡ 启用台区储能“峰谷套利收益”测算</span>
                  <input type="checkbox" id="chk-arb" checked onchange="toggleArbitrage()" style="width:18px;height:18px;accent-color:var(--primary);cursor:pointer;" />
                </label>
                <div id="calc-controls-arb"></div>
              </div>
              <div>
                <div class="calc-kpis">
                  <div class="calc-kpi highlight">
                    <div class="kpi-name">静态投资回收期</div>
                    <div class="calc-kpi-val" id="out-payback">-</div>
                    <div class="calc-kpi-sub" id="out-be-sub">盈亏平衡响应次数：-</div>
                  </div>
                  <div class="calc-kpi">
                    <div class="kpi-name">简化年度净经营收益</div>
                    <div class="calc-kpi-val" id="out-profit">-</div>
                    <div class="calc-kpi-sub" id="out-split">运营商/资源方：-</div>
                  </div>
                  <div class="calc-kpi">
                    <div class="kpi-name">年度合计总收入</div>
                    <div class="calc-kpi-val" id="out-total-rev">-</div>
                    <div class="calc-kpi-sub" id="out-rev-sub">响应 - 万 + 套利 - 万</div>
                  </div>
                  <div class="calc-kpi"><div class="kpi-name">实际可调容量</div><div class="calc-kpi-val" id="out-cap">-</div></div>
                  <div class="calc-kpi"><div class="kpi-name">年度有效响应电量</div><div class="calc-kpi-val" id="out-kwh">-</div></div>
                  <div class="calc-kpi"><div class="kpi-name">峰谷套利毛收益</div><div class="calc-kpi-val" id="out-arb">-</div></div>
                </div>
                <div class="two-col-eq">
                  <div>
                    <div style="font-size:12.5px;font-weight:600;margin-bottom:4px;">收入构成与运营成本对比（万元）</div>
                    <div id="chart-calc-bar" style="width:100%;height:230px;"></div>
                  </div>
                  <div>
                    <div style="font-size:12.5px;font-weight:600;margin-bottom:4px;">履约率敏感性与当前点（万元）</div>
                    <div id="chart-calc" style="width:100%;height:230px;"></div>
                  </div>
                </div>
              </div>
            </div>
            <div class="formula-box">
              <strong>计算公式与口径说明：</strong>
              实际可调容量(MW) ＝ 签约容量 × 实际可调用比例；
              年度有效响应电量(万kWh) ＝ 实际可调容量 × 1000 × 调用次数 × 单次时长 × 履约率 ÷ 10000；
              需求响应总收入(万元) ＝ 有效响应电量 × 补偿单价；
              峰谷套利毛收益(万元) ＝ [启用时] 储能容量(MWh) × 1000 × 日均循环 × 年运行天数 × 峰谷价差 ÷ 10000；
              运营商收入 ＝ (需求响应总收入 + 峰谷套利毛收益) × 运营商分成比例；
              简化年度净经营收益 ＝ 运营商收入 － 年度运营成本；
              静态投资回收期(年) ＝ 初始投资 ÷ 简化年度净经营收益（若净经营收益 ≤ 0 则显示“无法回收”）。
              <br/><strong>风险提示：</strong>未纳入电池衰减、充放电效率损耗、设备折旧、违约偏差惩罚与融资利息，各省规则差异大，不得将假设测算当作真实项目收益。
            </div>
          </div>
        </div>
      </section>

      <!-- 08 商业机会雷达 -->
      <section id="sec-08">
        <div class="sec-head" onclick="toggleSection('sec-08')">
          <h2 class="sec-title">08 招投标及商业机会雷达 <span class="sec-badge">7阶段生命周期跟踪</span></h2>
          <span class="sec-caret">▾</span>
        </div>
        <div class="sec-body">
          <div class="filter-bar" id="opp-filter-bar" style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:14px;">
            <select id="opp-region" onchange="filterOpps()" style="padding:5px 10px;border-radius:8px;border:1px solid var(--border);background:var(--card);color:var(--text);font-size:12.5px;">
              <option value="ALL">全部地区</option><option value="山东">山东</option><option value="黑龙江">黑龙江</option><option value="安徽">安徽</option><option value="四川">四川</option>
            </select>
            <button class="btn btn-primary" data-tier="ALL" onclick="setOppTier('ALL', this)"></button>
            <button class="btn" data-tier="A类" onclick="setOppTier('A类', this)"></button>
            <button class="btn" data-tier="B类" onclick="setOppTier('B类', this)"></button>
            <button class="btn" data-tier="C类" onclick="setOppTier('C类', this)"></button>
          </div>
          <div class="opp-cards" id="opp-cards"></div>
        </div>
      </section>

      <!-- 09 跟踪清单 -->
      <section id="sec-09">
        <div class="sec-head" onclick="toggleSection('sec-09')">
          <h2 class="sec-title">09 后续跟踪清单</h2>
          <span class="sec-caret">▾</span>
        </div>
        <div class="sec-body">
          <div class="card table-scroll">
            <table>
              <thead><tr><th>优先级</th><th>跟踪对象</th><th>当前阶段</th><th>下一关键节点 / 核实内容</th></tr></thead>
              <tbody>
                <tr><td><strong style="color:var(--danger)">高</strong></td><td>发改办能源〔2026〕814号文附件全文</td><td>已发通知，附件PDF待解析</td><td>拆解准入容量门槛、响应时间要求及基线核定条款</td></tr>
                <tr><td><strong style="color:var(--danger)">高</strong></td><td>能源局93个“AI+能源”试点（国网四川/南网VPP）</td><td>试点清单已公布</td><td>跟踪具体试点单位的软件采购招标公告与技术规范书</td></tr>
                <tr><td><strong style="color:var(--warn)">中</strong></td><td>安徽蚌埠2.56亿元VPP EPCO项目</td><td>中标候选人公示期</td><td>确认正式中标结果及5年运营期考核指标</td></tr>
                <tr><td><strong style="color:var(--warn)">中</strong></td><td>A股AI硬件与算力板块资金承接</td><td>高位缩量回调首日</td><td>观察两市成交额是否守住1.8万亿及业绩验证情况</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <!-- 10 综合研判 -->
      <section id="sec-10">
        <div class="sec-head" onclick="toggleSection('sec-10')">
          <h2 class="sec-title">10 今日综合研判</h2>
          <span class="sec-caret">▾</span>
        </div>
        <div class="sec-body">
          <div class="card">
            <p style="margin:0;"><strong>1. 投资方向：</strong>A股高位题材缩量分歧下，宜聚焦“真实在手订单+电网/能源央企数字化刚需”标的。<strong>2. 技术方向：</strong>“AI优化算法 + 电网物理拓扑与潮流校核”成能源局93项试点核心门槛。<strong>3. 商业机会：</strong>地方国资“VPP EPCO+长周期运营”与台区分布式储能走向批量招标。<strong>4. 警惕过度解读：</strong>签约容量≠实际调用结算收入。<strong>5. 能力复用：</strong>现有<strong>电网一张图（GIS/CIM）与计算推演引擎</strong>可直接赋能台区储能防逆流与VPP可调能力评估。<strong>6. 下一步：</strong>拆解814号文附件，跟踪国网四川电力试点招标。</p>
          </div>
        </div>
      </section>

      <!-- 11 来源记录 -->
      <section id="sec-11">
        <div class="sec-head" onclick="toggleSection('sec-11')">
          <h2 class="sec-title">11 来源及质量记录</h2>
          <span class="sec-caret">▾</span>
        </div>
        <div class="sec-body">
          <div class="card">
            <p style="margin:0 0 10px;font-size:13.5px;"><strong>执行统计：</strong>新增核验新闻 5 条｜打开核验原始网页 8 个｜A股双源交叉核验｜SVG 架构/拓扑/传导图 2 张｜ECharts 交互图表 5 张｜交互式测算工作台 1 套｜本地零CDN离线可渲染。</p>
            <p style="margin:0;font-size:12px;color:var(--text-muted);">免责声明：本报告所有内容仅供产业研究、商业决策及投资研究参考，不构成任何证券买卖建议。</p>
          </div>
        </div>
      </section>
    </main>
  </div>

  <div class="modal" id="svg-modal" onclick="if(event.target===this)this.classList.remove('open')">
    <div class="modal-body">
      <div style="display:flex;justify-content:flex-end;margin-bottom:8px;"><button class="btn" onclick="document.getElementById('svg-modal').classList.remove('open')">✕ 关闭</button></div>
      <div id="svg-modal-content" style="overflow:auto;"></div>
    </div>
  </div>

  <script>
    function toggleSidebar() { document.getElementById('sidebar').classList.toggle('open'); }
    function isDark() { return document.documentElement.classList.contains('dark'); }
    function toggleTheme() {
      document.documentElement.classList.toggle('dark');
      document.getElementById('themeBtn').textContent = isDark() ? '☀️ 浅色' : '🌙 深色';
      initAllCharts();
    }

    // Section collapse/expand & 3-tier reading mode
    function setSectionCollapsed(secId, collapsed) {
      const el = document.getElementById(secId);
      if (!el) return;
      el.classList.toggle('is-collapsed', collapsed);
      const caret = el.querySelector('.sec-caret');
      if (caret) caret.textContent = collapsed ? '▸' : '▾';
    }
    function toggleSection(secId) {
      const el = document.getElementById(secId);
      if (!el) return;
      setSectionCollapsed(secId, !el.classList.contains('is-collapsed'));
      setTimeout(() => VizLib.resizeAll(), 60);
    }
    function setReadMode(mode, btn) {
      document.body.classList.remove('mode-30s', 'mode-3m', 'mode-15m');
      document.body.classList.add(mode);
      document.querySelectorAll('.mode-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');

      const allSecs = ['sec-02','sec-03','sec-04','sec-05','sec-06','sec-07','sec-08','sec-09','sec-10','sec-11'];
      if (mode === 'mode-30s') {
        const keep = new Set(['sec-02', 'sec-03', 'sec-10']);
        allSecs.forEach(id => setSectionCollapsed(id, !keep.has(id)));
      } else if (mode === 'mode-3m') {
        const keep = new Set(['sec-02', 'sec-03', 'sec-04', 'sec-05', 'sec-08', 'sec-10']);
        allSecs.forEach(id => setSectionCollapsed(id, !keep.has(id)));
      } else {
        allSecs.forEach(id => setSectionCollapsed(id, false));
      }
      setTimeout(() => VizLib.resizeAll(), 80);
    }

    function openSvgModal(id) {
      document.getElementById('svg-modal-content').innerHTML = document.getElementById(id).innerHTML;
      document.getElementById('svg-modal').classList.add('open');
    }
    function downloadSvg(id, filename) {
      const svg = document.getElementById(id).querySelector('svg');
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([svg.outerHTML], { type: 'image/svg+xml;charset=utf-8' }));
      a.download = filename; a.click();
    }

    // Opportunities Data, Dynamic Counts & Lifecycle
    const oppData = [
      { tier: 'A类', region: '山东', step: 3, name: '山东聊城东阿县750个公用配电台区800套储能EPC', owner: '山东建安恒业新能源开发有限公司', budget: '1.65亿元（约0.79元/Wh）', fit: '台区拓扑建模、配网承载力与防逆流群控', next: '跟踪开标结果及EMS软件分包需求', url: 'https://www.ditan.com/news/bidding/105731.html', src: '低碳网' },
      { tier: 'A类', region: '黑龙江', step: 3, name: '黑龙江大庆大同区100MW/400MWh构网型独立储能', owner: '黑龙江省创轩鹏晟科技有限公司', budget: '待开标披露', fit: '构网型PCS电磁/机电暂态仿真与并网评估', next: '跟踪中标联合体及并网测试服务采购', url: 'https://www.cpem.org.cn/list35/120618.html', src: 'CPEM' },
      { tier: 'B类', region: '安徽', step: 4, name: '安徽蚌埠龙子湖区智慧能源虚拟电厂EPCO', owner: '蚌埠市新图能源发展有限公司', budget: '限价3.31亿 / 第一候选人2.56亿', fit: '光储充微电网+VPP+售电平台+5年运营参考', next: '确认正式中标通知书及平台交付接口', url: 'https://www.ditan.com/news/bidding/105731.html', src: '低碳网' },
      { tier: 'C类', region: '四川', step: 0, name: '四川赛孚迅×四川能源新型能源集团（潜在线索）', owner: '四川能源新型能源集团等', budget: '未披露（首批试点筹备）', fit: '西南地区绿电直连与VPP聚合软件合作切入', next: '核实首个试点项目立项与技术需求', url: 'https://www.ne21.com/news/show-234837.html', src: '世纪新能源网' }
    ];
    let currentOppTier = 'ALL';
    function updateOppCounts() {
      const cnt = {
        ALL: oppData.length,
        'A类': oppData.filter(o => o.tier === 'A类').length,
        'B类': oppData.filter(o => o.tier === 'B类').length,
        'C类': oppData.filter(o => o.tier === 'C类').length
      };
      const labels = {
        ALL: `全部 (${cnt.ALL})`,
        'A类': `A类（已进入采购 ${cnt['A类']}）`,
        'B类': `B类（已确认建设 ${cnt['B类']}）`,
        'C类': `C类（潜在线索 ${cnt['C类']}）`
      };
      document.querySelectorAll('#opp-filter-bar button[data-tier]').forEach(btn => {
        btn.textContent = labels[btn.dataset.tier];
      });
    }
    function setOppTier(tier, btn) {
      currentOppTier = tier;
      document.querySelectorAll('#opp-filter-bar .btn').forEach(b => b.classList.remove('btn-primary'));
      btn.classList.add('btn-primary');
      filterOpps();
    }
    function filterOpps() {
      const reg = document.getElementById('opp-region').value;
      const list = oppData.filter(o => (currentOppTier === 'ALL' || o.tier === currentOppTier) && (reg === 'ALL' || o.region === reg));
      document.getElementById('opp-cards').innerHTML = list.map(o => `
        <div class="opp-card">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
            <span class="tag tag-policy">${o.tier}</span>
            <span style="font-size:12px;color:var(--text-muted);">${o.region} · ${o.owner}</span>
          </div>
          <h4 style="margin:8px 0 4px;font-size:15px;">${o.name}</h4>
          <div style="font-size:12.5px;color:var(--primary);font-weight:600;">预算/报价：${o.budget}</div>
          ${VizLib.renderLifecycleBar(o.step)}
          <div style="font-size:12.5px;margin-bottom:4px;"><strong>电网一张图关联：</strong>${o.fit}</div>
          <div style="font-size:12.5px;color:var(--text-muted);"><strong>下一节点：</strong>${o.next} ｜ <a href="${o.url}" target="_blank">${o.src} ↗</a></div>
        </div>
      `).join('');
    }

    // Calculator (VPP + Storage Peak-Valley Arbitrage)
    const vppSchema = [
      { key: 'cap', label: '签约聚合容量 (MW)', min: 10, max: 500, step: 5 },
      { key: 'avail', label: '实际可调用比例 (%)', min: 10, max: 100, step: 5 },
      { key: 'calls', label: '年度有效调用次数 (次)', min: 1, max: 120, step: 1 },
      { key: 'hours', label: '单次响应时长 (小时)', min: 0.5, max: 6, step: 0.5 },
      { key: 'price', label: '响应补偿单价 (元/kWh)', min: 0.2, max: 4.0, step: 0.1 },
      { key: 'perf', label: '履约率 (%)', min: 40, max: 100, step: 2 },
      { key: 'share', label: '运营商收益分成比例 (%)', min: 5, max: 50, step: 1 },
      { key: 'opex', label: '年度运营成本 (万元)', min: 20, max: 500, step: 10 },
      { key: 'capex', label: '初始建设投资 (万元)', min: 50, max: 2000, step: 50 }
    ];
    const arbSchema = [
      { key: 'esCap', label: '台区储能配置容量 (MWh)', min: 0, max: 200, step: 2 },
      { key: 'cycles', label: '日均充放电循环次数 (次/天)', min: 0, max: 2.5, step: 0.5 },
      { key: 'spread', label: '峰谷平均价差 (元/kWh)', min: 0.1, max: 1.5, step: 0.05 },
      { key: 'days', label: '年运行天数 (天)', min: 100, max: 365, step: 5 }
    ];
    const allSchema = [...vppSchema, ...arbSchema];
    const scenarios = {
      conservative: { cap: 80, avail: 30, calls: 15, hours: 1.5, price: 0.8, perf: 75, share: 15, opex: 120, capex: 400, esCap: 10, cycles: 1.0, spread: 0.45, days: 260, arbEnabled: true },
      base:         { cap: 100, avail: 45, calls: 30, hours: 2.0, price: 1.5, perf: 85, share: 20, opex: 120, capex: 400, esCap: 20, cycles: 1.0, spread: 0.65, days: 300, arbEnabled: true },
      optimistic:   { cap: 150, avail: 60, calls: 50, hours: 2.5, price: 2.2, perf: 95, share: 25, opex: 140, capex: 450, esCap: 40, cycles: 1.5, spread: 0.80, days: 330, arbEnabled: true }
    };
    const state = { ...scenarios.base };

    function renderCtrlGroup(elId, schema) {
      document.getElementById(elId).innerHTML = schema.map(s => `
        <div class="ctrl-row"><div class="ctrl-top"><span>${s.label}</span></div>
        <div class="ctrl-inputs">
          <input type="range" id="r-${s.key}" min="${s.min}" max="${s.max}" step="${s.step}" value="${state[s.key]}" oninput="syncInput('${s.key}', this.value)">
          <input type="number" id="n-${s.key}" min="${s.min}" max="${s.max}" step="${s.step}" value="${state[s.key]}" oninput="syncInput('${s.key}', this.value)" onblur="clampInput('${s.key}', this.value)">
        </div></div>`).join('');
    }
    function highlightScenario(id) {
      ['conservative', 'base', 'optimistic', 'custom'].forEach(k => {
        const b = document.getElementById('sc-' + k);
        if (b) b.classList.toggle('btn-primary', k === id);
      });
    }
    function syncInput(key, val) {
      const s = allSchema.find(x => x.key === key);
      let num = parseFloat(val); if (isNaN(num)) return;
      num = Math.max(s.min, Math.min(s.max, num)); state[key] = num;
      document.getElementById('r-' + key).value = num;
      highlightScenario('custom');
      updateCalc();
    }
    function clampInput(key, val) {
      const s = allSchema.find(x => x.key === key);
      let num = parseFloat(val);
      if (isNaN(num)) num = state[key];
      num = Math.max(s.min, Math.min(s.max, num)); state[key] = num;
      document.getElementById('r-' + key).value = num;
      document.getElementById('n-' + key).value = num;
      updateCalc();
    }
    function toggleArbitrage() {
      state.arbEnabled = document.getElementById('chk-arb').checked;
      document.getElementById('calc-controls-arb').style.opacity = state.arbEnabled ? '1' : '0.45';
      highlightScenario('custom');
      updateCalc();
    }
    function applyScenario(name) {
      Object.assign(state, scenarios[name]);
      allSchema.forEach(s => {
        document.getElementById('r-' + s.key).value = state[s.key];
        document.getElementById('n-' + s.key).value = state[s.key];
      });
      document.getElementById('chk-arb').checked = state.arbEnabled;
      document.getElementById('calc-controls-arb').style.opacity = state.arbEnabled ? '1' : '0.45';
      highlightScenario(name);
      updateCalc();
    }
    function computeMetrics(st) {
      const adjCap = st.cap * (st.avail / 100);
      const kwhWan = adjCap * 1000 * st.calls * st.hours * (st.perf / 100) / 10000;
      const respRev = kwhWan * st.price;
      const arbRev = st.arbEnabled ? (st.esCap * 1000 * st.cycles * st.days * st.spread / 10000) : 0;
      const totalRev = respRev + arbRev;
      const opRev = totalRev * (st.share / 100);
      const resRev = totalRev - opRev;
      const profit = opRev - st.opex;
      const revPerCall = adjCap * 1000 * st.hours * (st.perf / 100) * st.price * (st.share / 100) / 10000;
      const netOpexAfterArb = Math.max(0, st.opex - arbRev * (st.share / 100));
      const beCalls = revPerCall > 0 ? Math.ceil(netOpexAfterArb / revPerCall) : Infinity;
      const payback = profit > 0 ? (st.capex / profit).toFixed(1) + ' 年' : '无法回收';
      return { adjCap, kwhWan, respRev, arbRev, totalRev, opRev, resRev, profit, beCalls, payback };
    }
    function updateCalc() {
      const m = computeMetrics(state);
      const pbEl = document.getElementById('out-payback');
      pbEl.textContent = m.payback;
      pbEl.style.color = m.profit > 0 ? 'var(--primary)' : 'var(--danger)';
      document.getElementById('out-be-sub').textContent = `盈亏平衡响应次数：${isFinite(m.beCalls) ? m.beCalls + ' 次/年' : '∞'}`;
      const pEl = document.getElementById('out-profit');
      pEl.textContent = m.profit.toFixed(1) + ' 万元';
      pEl.style.color = m.profit >= 0 ? 'var(--primary)' : 'var(--danger)';
      document.getElementById('out-split').textContent = `运营商 ${m.opRev.toFixed(1)} / 资源方 ${m.resRev.toFixed(1)} 万`;
      document.getElementById('out-total-rev').textContent = m.totalRev.toFixed(1) + ' 万元';
      document.getElementById('out-rev-sub').textContent = `响应 ${m.respRev.toFixed(1)} 万 + 套利 ${m.arbRev.toFixed(1)} 万`;
      document.getElementById('out-cap').textContent = m.adjCap.toFixed(1) + ' MW';
      document.getElementById('out-kwh').textContent = m.kwhWan.toFixed(1) + ' 万kWh';
      document.getElementById('out-arb').textContent = m.arbRev.toFixed(1) + ' 万元';
      renderCalcCharts(m);
    }
    function exportCalc(fmt) {
      const m = computeMetrics(state);
      const content = fmt === 'json'
        ? JSON.stringify({ params: state, results: m }, null, 2)
        : '指标,数值\n' + Object.entries({ ...state, ...m }).map(([k, v]) => `${k},${v}`).join('\n');
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([content], { type: fmt === 'json' ? 'application/json' : 'text/csv;charset=utf-8' }));
      a.download = `vpp-calculator-2026-12-01.${fmt}`; a.click();
    }

    function cPalette() { return { text: isDark() ? '#CBD5E1' : '#334155', grid: isDark() ? '#1E293B' : '#E2E8F0' }; }

    function renderCalcCharts(m) {
      const c = cPalette();
      VizLib.registerChart('chart-calc-bar', () => ({
        tooltip: { trigger: 'axis' }, grid: { left: 46, right: 12, top: 24, bottom: 26 },
        xAxis: { type: 'category', data: ['合计收入', '运营商分成', '运营成本', '净经营收益'], axisLabel: { color: c.text, fontSize: 10.5 } },
        yAxis: { type: 'value', axisLabel: { color: c.text }, splitLine: { lineStyle: { color: c.grid } } },
        series: [{
          type: 'bar', barWidth: 24,
          data: [
            { value: +m.totalRev.toFixed(1), itemStyle: { color: '#397B8D' }, label: { show: true, position: 'top', color: c.text } },
            { value: +m.opRev.toFixed(1), itemStyle: { color: '#0D9488' }, label: { show: true, position: 'top', color: c.text } },
            { value: +state.opex.toFixed(1), itemStyle: { color: '#64748B' }, label: { show: true, position: 'top', color: c.text } },
            { value: +m.profit.toFixed(1), itemStyle: { color: m.profit >= 0 ? '#0D9488' : '#DC2626' }, label: { show: true, position: m.profit >= 0 ? 'top' : 'bottom', color: c.text } }
          ]
        }]
      }));

      const perfs = [40, 55, 70, 85, 100];
      VizLib.registerChart('chart-calc', () => ({
        tooltip: { trigger: 'axis' }, grid: { left: 46, right: 16, top: 24, bottom: 26 },
        xAxis: { type: 'category', data: perfs.map(p => p + '%'), axisLabel: { color: c.text } },
        yAxis: { type: 'value', axisLabel: { color: c.text }, splitLine: { lineStyle: { color: c.grid } } },
        series: [{
          name: '净收益(万元)', type: 'line', smooth: true,
          data: perfs.map(p => +computeMetrics({ ...state, perf: p }).profit.toFixed(1)),
          lineStyle: { width: 3, color: '#0D9488' }, itemStyle: { color: '#0D9488' },
          areaStyle: { color: 'rgba(13,148,136,0.14)' },
          markLine: { silent: true, data: [{ yAxis: 0 }], lineStyle: { color: '#DC2626', type: 'dashed' } },
          markPoint: { data: [{ name: '当前', coord: [perfs.reduce((a,b)=>Math.abs(b-state.perf)<Math.abs(a-state.perf)?b:a) + '%', +m.profit.toFixed(1)] }], itemStyle: { color: '#D97706' } }
        }]
      }));
    }

    function initAllCharts() {
      const c = cPalette();
      VizLib.registerChart('chart-market', () => ({
        tooltip: { trigger: 'axis', valueFormatter: (v) => (v >= 0 ? '+' : '') + Number(v).toFixed(2) + '%' },
        grid: { left: 48, right: 16, top: 28, bottom: 42 },
        xAxis: { type: 'category', data: ['上证', '深证', '创业板', '科创50', '道指', '标普500', '纳指'], axisLabel: { color: c.text, interval: 0, fontSize: 11 } },
        yAxis: { type: 'value', axisLabel: { color: c.text, formatter: '{value}%' }, splitLine: { lineStyle: { color: c.grid } } },
        series: [{
          type: 'bar',
          data: [-0.58, -1.37, -2.88, -3.54, 0.10, 0.65, 1.45].map(v => ({
            value: v,
            itemStyle: { color: v >= 0 ? '#DC2626' : '#16A34A', borderRadius: v >= 0 ? [4,4,0,0] : [0,0,4,4] },
            label: {
              show: true,
              position: v >= 0 ? 'top' : 'bottom',
              color: c.text,
              fontSize: 11,
              formatter: () => (v >= 0 ? '+' : '') + v.toFixed(2) + '%'
            }
          }))
        }]
      }));

      VizLib.registerChart('chart-pilots', () => ({
        tooltip: { trigger: 'axis' }, grid: { left: 105, right: 20, top: 10, bottom: 22 },
        xAxis: { type: 'value', minInterval: 1, axisLabel: { color: c.text, formatter: (v) => Number.isInteger(v) ? v : '' }, splitLine: { lineStyle: { color: c.grid } } },
        yAxis: { type: 'category', data: ['车网互动', '算电协同', '零碳园区', '区域综合能源', '储能诊断', '绿氢寻优', 'VPP多时空协同'], axisLabel: { color: c.text, fontSize: 11 } },
        series: [{ type: 'bar', data: [2, 2, 2, 2, 3, 3, 4], itemStyle: { color: '#397B8D', borderRadius: [0,4,4,0] }, barWidth: 14, label: { show: true, position: 'right', color: c.text } }]
      }));

      VizLib.registerChart('chart-bidding', () => ({
        tooltip: { trigger: 'axis' }, grid: { left: 116, right: 26, top: 14, bottom: 24 },
        xAxis: { type: 'value', name: '元/Wh', nameTextStyle: { color: c.text }, axisLabel: { color: c.text }, splitLine: { lineStyle: { color: c.grid } } },
        yAxis: { type: 'category', data: ['辽宁铁岭(设备)', '安徽六安(EPC)', '山东东阿(台区EPC)', '宁夏中卫(EPC)'], axisLabel: { color: c.text, fontSize: 11 } },
        series: [{ type: 'bar', data: [{ value: 0.58, itemStyle: { color: '#64748B' } }, { value: 0.753, itemStyle: { color: '#397B8D' } }, { value: 0.79, itemStyle: { color: '#0D9488' } }, { value: 0.914, itemStyle: { color: '#16858D' } }], barWidth: 18, label: { show: true, position: 'right', color: c.text, formatter: '{c}' } }]
      }));
      updateCalc();
    }

    window.addEventListener('resize', () => VizLib.resizeAll());
    updateOppCounts();
    filterOpps();
    renderCtrlGroup('calc-controls-vpp', vppSchema);
    renderCtrlGroup('calc-controls-arb', arbSchema);
    initAllCharts();
  </script>
</body>
</html>
"""

ws_html = HTML_TEMPLATE.replace("__ECHARTS_TAG__", '<script src="./assets/echarts.min.js"></script>').replace("__VIZ_LIB__", VIZ_JS)
OUT_WORKSPACE.write_text(ws_html, encoding="utf-8")

artifact_html = HTML_TEMPLATE.replace("__ECHARTS_TAG__", f"<script>{ECHARTS_JS}</script>").replace("__VIZ_LIB__", VIZ_JS)
OUT_ARTIFACT.write_text(artifact_html, encoding="utf-8")

print(f"Built workspace HTML ({len(ws_html)} bytes) and self-contained artifact HTML ({len(artifact_html)} bytes)")
