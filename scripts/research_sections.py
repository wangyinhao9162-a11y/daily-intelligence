"""Research figures and scenario inputs shared by the daily editions."""
from html import escape

BASE_RESEARCH = {
    "title": "从电网一张图到可结算的能源运营",
    "finding": "先统一资源、拓扑和表计，再验证资源在网络约束下的实际可调能力。最后把一次调用的申报、执行、计量和分账做成可复核的闭环。",
    "buyer": "面向省地电网的数字化和调控部门，以及掌握园区负荷、充换电和储能资源的虚拟电厂运营商。",
    "reuse": "省侧一张图和气象融合负责把设备、表计、天气与负荷预测对齐；计算推演负责容量校核、风险仿真和运行方式比较。两块分别验收，复用统一的资源编码。",
    "gap": "核对表计映射、基线版本、分区聚合和结算时段。构网型储能另外验证暂态性能与并网测试，不能用可调容量代替。",
    "next_check": "先拿一个资源包做端到端回放。对齐申报曲线、调度指令、实测电量和逐户账单，再决定扩容和收费模式。",
    "risk": "签约容量与实际履约电量有不同口径。项目回报需要地方准入细则、真实调用和结算记录验证。",
    "source_ids": [],
}

LAYERS = (
    ("资源底座", "GIS / CIM · 表计 · 负荷 · 气象"),
    ("计算推演", "拓扑校核 · 承载力 · 出力预测"),
    ("可调能力", "聚合 · 申报 · 调用 · 履约"),
    ("市场结算", "基线 · 计量 · 对账 · 分成"),
)
MATRIX = (
    ("GIS / CIM 与设备编码", "核心能力", "直接复用", "需适配", "资源建档"),
    ("省侧一张图与气象", "核心能力", "预测输入", "需适配", "辅助监视"),
    ("潮流校核与故障推演", "结果展示", "核心能力", "容量校核", "并网评估"),
    ("电磁暂态与并网测试", "结果展示", "专项仿真", "择需使用", "核心能力"),
    ("基线、履约与结算", "择需接入", "提供约束", "新增能力", "视规则接入"),
)


def e(value):
    return escape(str(value), quote=True)


def cover_figure():
    # The grid ties the visual treatment to the model used in the body.
    return """<figure class="cover-figure" aria-labelledby="cover-fig-title">
  <div class="figure-meta"><span id="cover-fig-title">从电网到能源运营</span><span>方法示意</span></div>
  <div class="cover-map">
    <div class="map-resources"><span>设备拓扑</span><span>量测表计</span><span>气象预测</span></div>
    <div class="map-arrows" aria-hidden="true"></div>
    <div class="map-core"><strong>电网一张图</strong><span>统一模型 <b>×</b> 计算推演</span></div>
    <div class="map-arrows" aria-hidden="true"></div>
    <div class="map-resources"><span>调节能力</span><span>调用校核</span><span>计量结算</span></div>
  </div>
</figure>"""


def compact_thesis(research):
    labels = (("finding", "核心判断"), ("buyer", "面向谁"), ("next_check", "下一步核验"))
    return '<dl class="thesis-list">' + "".join(
        f'<div><dt>{label}</dt><dd>{e(research[key])}</dd></div>' for key, label in labels
    ) + "</dl>"


def research_panel(research, sources):
    links = "".join(
        f'<li><a href="{e(source["url"])}" target="_blank" rel="noopener noreferrer">{e(source["title"])} ↗</a></li>'
        for source in sources if source["id"] in research.get("source_ids", [])
    )
    layers = "".join(
        f'<li><strong>{title}</strong><span>{detail}</span></li>' for title, detail in LAYERS
    )
    rows = "".join(
        "<tr>" + f'<th scope="row">{name}</th>' + "".join(
            f'<td data-emphasis="{str(value in {"核心能力", "新增能力"}).lower()}">{value}</td>' for value in values
        ) + "</tr>" for name, *values in MATRIX
    )
    fields = (
        ("能力怎么复用", research["reuse"]), ("要补的环节", research["gap"]),
        ("最先验证什么", research["next_check"]), ("什么会推翻判断", research["risk"]),
    )
    reasoning = "".join(f'<div><h3>{label}</h3><p>{e(value)}</p></div>' for label, value in fields)
    basis = f'<ul class="source-list">{links}</ul>' if links else ""
    return f"""
<div class="research-title"><h3>{e(research['title'])}</h3><p>{e(research['finding'])}</p></div>
<figure class="research-figure">
  <div class="figure-heading"><h3>电网模型如何接入能源运营</h3><span>产品架构推演</span></div>
  <ol class="layers">{layers}</ol>
  <figcaption>拓扑与气象进入预测和校核，调度调用及实际计量进入结算。该图描述产品能力关系。</figcaption>
</figure>
<div class="research-reasoning">{reasoning}</div>
<div class="table-shell" role="region" aria-label="能力复用矩阵" tabindex="0">
  <table class="matrix">
    <caption>能力复用矩阵 <span>定性工程判断</span></caption>
    <thead><tr><th scope="col">能力</th><th scope="col">电网一张图</th><th scope="col">计算推演</th><th scope="col">虚拟电厂</th><th scope="col">构网型储能</th></tr></thead>
    <tbody>{rows}</tbody>
  </table>
</div>
{basis}
"""


def market_panel(market, sources):
    if not market:
        return '<p class="measure-note">尚未取得可交叉核对的收盘数据。待补交易日和数据来源后更新。</p>'
    figures = "".join(
        f'<div><span>{e(metric["name"])}</span><strong>{e(metric["value"])}</strong>'
        f'<small data-trend="{e(metric.get("trend", ""))}">{e(metric.get("change", ""))}</small></div>'
        for metric in market["metrics"]
    )
    links = " · ".join(
        f'<a href="{e(source["url"])}" target="_blank" rel="noopener noreferrer">{e(source["source_name"])} ↗</a>'
        for source in sources if source["id"] in market["source_ids"]
    )
    return f"""
<div class="market-date">收盘日期 <time>{e(market['date'])}</time></div>
<div class="market-board">{figures}</div>
<p class="measure-note">{e(market['basis'])} · {links}</p>
"""


MODELS = {
    "software": {
        "label": "能源软件商业化",
        "fields": (
            ("clients", "年度新增客户", "家", 1, 40, 1, 5),
            ("contract", "单客户建设合同", "万元", 0, 600, 5, 150),
            ("service", "单客户年度服务费", "万元", 0, 120, 1, 20),
            ("cost", "建设交付成本率", "%", 0, 100, 1, 45),
            ("fixed", "年度固定成本", "万元", 0, 1000, 5, 300),
        ),
        "results": (("revenue", "建设与服务收入", "850 万元"), ("profit", "简化经营收益", "212.5 万元"),
                    ("recurring", "年度服务收入", "100 万元"), ("breakEven", "盈亏平衡客户数", "3 家")),
        "note": "收入 = 客户数 ×（建设合同 + 年度服务费）。收益扣除建设交付成本与年度固定成本。假设同年完成验收并获得全年服务费，未计回款、税费及融资。",
    },
    "vpp": {
        "label": "虚拟电厂与台区储能",
        "fields": (
            ("signed", "签约容量", "MW", 1, 150, 1, 25),
            ("availability", "可调用比例", "%", 0, 100, 1, 65),
            ("calls", "年度调用次数", "次", 0, 180, 1, 40),
            ("hours", "单次响应时长", "小时", 0.25, 6, 0.25, 2),
            ("performance", "履约率", "%", 0, 100, 1, 85),
            ("price", "响应补偿单价", "元/kWh", 0, 4, 0.05, 1.5),
            ("arbitrage", "储能年净价差收入", "万元", 0, 250, 5, 40),
            ("share", "运营方分成", "%", 0, 100, 1, 55),
            ("opex", "年运营成本", "万元", 0, 500, 5, 50),
            ("capex", "初始投入", "万元", 0, 2000, 5, 200),
        ),
        "results": (("capacity", "可调用容量", "16.25 MW"), ("response", "响应毛收入", "165.75 万元"),
                    ("profit", "运营方年净收益", "63.16 万元"), ("payback", "静态回收期", "3.17 年")),
        "note": "响应收入以实际可调容量、响应时长及履约率折算；运营收益是响应与储能价差收入按运营方比例分成后扣减运营成本。价差收入需预先扣除充电成本和损耗，并排除与需求响应重叠时段。",
    },
}


def simulator(active="software"):
    buttons = "".join(
        f'<button type="button" data-simulator="{key}" aria-controls="calc-{key}" aria-pressed="{str(key == active).lower()}">{model["label"]}</button>'
        for key, model in MODELS.items()
    )
    forms = []
    for key, model in MODELS.items():
        fields = "".join(
            f'<div class="calc-field"><label for="{key}-{name}">{label}<small>{unit}</small></label>'
            f'<input type="number" id="{key}-{name}" name="{name}" min="{low}" max="{high}" '
            f'step="{step}" value="{default}" data-label="{label}" data-unit="{unit}" '
            f'aria-describedby="{key}-{name}-error" required>'
            f'<p class="field-error" id="{key}-{name}-error" hidden></p></div>'
            for name, label, unit, low, high, step, default in model["fields"]
        )
        results = "".join(
            f'<div><span id="{key}-result-{name}">{label}</span>'
            f'<output data-result="{name}" aria-live="off" aria-labelledby="{key}-result-{name}">{initial}</output></div>'
            for name, label, initial in model["results"]
        )
        forms.append(f"""
<form class="simulator" novalidate data-model="{key}" id="calc-{key}"{' hidden' if key != active else ''}>
  <div class="calc-presets controls" role="group" aria-label="假设情景">
    <button type="button" data-scenario="low" aria-pressed="false">保守</button>
    <button type="button" data-scenario="base" aria-pressed="true">基准</button>
    <button type="button" data-scenario="high" aria-pressed="false">乐观</button>
    <button type="button" data-export>导出 CSV</button>
  </div>
  <div class="calc-layout">
    <div><h3>测算参数</h3><div class="calc-fields">{fields}</div></div>
    <div>
      <h3>测算结果</h3><p class="calc-message" data-calc-message hidden></p>
      <p class="visually-hidden" data-calc-status role="status"></p>
      <div class="calc-results">{results}</div>
      <figure class="sensitivity"><figcaption>{'新增客户数' if key == 'software' else '年度调用次数'}变化对年度收益的影响（万元）</figcaption>
        <p class="sensitivity-note" data-sensitivity-note></p><div data-sensitivity></div></figure>
    </div>
  </div>
  <p class="measure-note">{model['note']}</p>
</form>""")
    return f'<div class="controls calc-tabs" role="group" aria-label="测算模型">{buttons}</div>' + "".join(forms)
