"""Exercise the published design and calculators at desktop and phone widths."""
from functools import partial
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def main():
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(ROOT))) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        issue = "reports/2026-12-02/index.html"
        try:
            with sync_playwright() as browser_api:
                browser = browser_api.chromium.launch(channel="chromium")
                for width in (1440, 390, 320):
                    page = browser.new_page(viewport={"width": width, "height": 844})
                    errors = []
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto(f"{base}/")
                    expect(page.get_by_role("heading", level=1)).to_be_visible()
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    latest = page.get_by_role("link", name="阅读完整简报", exact=True)
                    page.keyboard.press("Tab")
                    expect(page.get_by_role("link", name="跳到正文")).to_be_focused()
                    assert latest.bounding_box()["height"] >= 44
                    if width == 390 and len(page.locator("h1").inner_text()) <= 40:
                        assert latest.bounding_box()["y"] + latest.bounding_box()["height"] <= 844
                    latest_url = latest.get_attribute("href")
                    latest.click()
                    assert page.url.endswith(latest_url)
                    page.goto(f"{base}/{issue}")
                    expect(page.get_by_role("heading", name="电网一张图与计算推演", exact=True)).to_be_visible()
                    expect(page.locator(".market-board")).to_contain_text("18,996 亿")
                    expect(page.locator("#calc-software output[data-result=profit]")).to_have_text("212.5 万元")
                    clients = page.locator("#software-clients")
                    clients.fill("999")
                    expect(clients).to_have_attribute("aria-invalid", "true")
                    expect(page.locator("#software-clients-error")).to_have_text("年度新增客户请输入 1–40 家。")
                    expect(page.locator("#calc-software [data-export]")).to_be_disabled()
                    page.get_by_role("button", name="保守", exact=True).click()
                    expect(clients).not_to_have_attribute("aria-invalid", "true")
                    expect(page.locator("#calc-software .sensitivity-current")).to_have_text("当前假设")
                    expect(page.locator("#calc-software output[data-result=profit]")).to_have_text("-161 万元")
                    page.get_by_role("button", name="虚拟电厂与台区储能", exact=True).click()
                    expect(page.locator("#calc-vpp output[data-result=payback]")).to_have_text("3.17 年")
                    page.locator("#calc-vpp input[name=calls]").fill("0")
                    expect(page.locator("#calc-vpp output[data-result=payback]")).to_have_text("无法回收")
                    page.get_by_role("button", name="摘要", exact=True).click()
                    expect(page.locator("#calculator")).to_be_hidden()
                    expect(page.locator('.jumps a[href="#calculator"]')).to_be_hidden()
                    page.get_by_role("link", name="查看全文并打开测算", exact=True).press("Enter")
                    expect(page.locator("#calculator")).to_be_visible()
                    expect(page.locator("#calculator h2")).to_be_focused()
                    expect(page.locator("#reading-status")).to_have_text("已切换到全文")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    page.goto(f"{base}/reports/index.html")
                    search = page.get_by_role("searchbox")
                    search.fill("2026-12-02")
                    expect(page.get_by_role("status")).to_have_text("显示 1 期")
                    assert page.url.endswith("?q=2026-12-02")
                    page.reload()
                    expect(search).to_have_value("2026-12-02")
                    search.fill("没有匹配的测试词")
                    expect(page.get_by_role("status")).to_contain_text("未找到匹配简报")
                    page.get_by_role("button", name="清除筛选").click()
                    expect(search).to_be_focused()
                    expect(search).to_have_value("")
                    assert "?q=" not in page.url
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    page.goto(f"{base}/workbench.html")
                    expect(page.locator("#status")).to_contain_text("归档实际记录")
                    expect(page.locator("#kpis .wb-kpi")).to_have_count(3)
                    expect(page.locator("#province-map button")).to_have_count(34)
                    page.locator("#province-map button").filter(has_text="四川").click()
                    expect(page.locator("#province")).to_have_value("四川")
                    page.locator("#province-map button").filter(has_text="四川").click()
                    expect(page.locator("#province")).to_have_value("")
                    expect(page.get_by_role("link", name="系统与成本中心", exact=True)).to_be_visible()

                    page.locator("#query").fill("没有匹配的测试词")
                    expect(page.locator("#news")).to_contain_text("暂无匹配")
                    page.locator("#range").select_option("all")
                    page.locator("#query").fill("2026-12-03")
                    expect(page.locator("#news article").first).to_contain_text("2026-12-03")
                    page.locator("#query").fill("")
                    page.locator("[data-theme-toggle]").click()
                    assert page.locator("html").get_attribute("data-theme") in ("dark", "light")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    page.goto(f"{base}/review.html")
                    expect(page.locator("#review-status")).to_contain_text("最新归档")
                    expect(page.locator("#review-kpis article")).to_have_count(7)
                    expect(page.locator("#review-budget")).to_contain_text("研判剩余")
                    expect(page.locator("#review-list article")).not_to_have_count(0)
                    page.locator("#review-filter").select_option("passed")
                    expect(page.locator("#review-list")).to_contain_text("暂无符合条件")
                    page.reload()
                    expect(page.locator("#review-list article")).not_to_have_count(0)
                    page.locator("[data-theme-toggle]").click()
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    # The paid engine is mocked; verify UI persistence with a stable audit snapshot.
                    fixture = json.loads((ROOT / "reports/workbench.json").read_text())
                    sample = fixture["reviews"][0]
                    sample.update(status="passed", reviewed_at="2026-12-24T10:00:00+08:00",
                                  model="gpt-6.1-terra", quote="Mock 原文证据", excerpt="Mock 原文证据",
                                  final_judgment="Mock 已审核判断", input_tokens=200, output_tokens=100,
                                  cost_usd=0.0007)
                    day = fixture["editions"][0]["date"]
                    fixture["model_usage"] = [
                        {"day":day,"provider":"openai","cost_usd":0.001,"reserved_usd":0.01,"input_tokens":200,"output_tokens":100},
                        {"day":day,"provider":"deepseek","cost_usd":0.002}
                    ]
                    fixture["openai_cumulative_cost_usd"] = 0.009
                    page.route("**/reports/workbench.json", lambda route: route.fulfill(json=fixture))
                    page.reload()
                    page.locator("#review-filter").select_option("passed")
                    expect(page.locator("#review-list")).to_contain_text("Mock 已审核判断")
                    expect(page.locator("#model-stats")).to_contain_text("DeepSeek 调用 1 次")
                    expect(page.locator("#model-stats")).to_contain_text("GPT 输入 200 Token · GPT 输出 100 Token")
                    expect(page.locator("#model-stats")).to_contain_text("累计费用 $0.009000 · 预算使用 2.5%")
                    page.reload()
                    expect(page.locator("#review-list")).to_contain_text("GPT 审核通过")
                    page.unroute("**/reports/workbench.json")
                    page.goto(f"{base}/costs.html")
                    expect(page.locator("#cost-kpis article")).to_have_count(9)
                    expect(page.locator("#cost-kpis")).to_contain_text("$0.050000")
                    expect(page.locator("#cost-kpis")).to_contain_text("$0.040000")
                    expect(page.locator("#cost-kpis")).to_contain_text("$0.010000")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    page.goto(f"{base}/assistant.html")
                    page.locator("#question").fill("虚拟电厂")
                    page.locator("#submit").click()
                    expect(page.locator("#messages")).to_contain_text("产业情报助手")
                    expect(page.locator("#messages")).to_contain_text("历史资料")
                    page.locator("#clear").click()
                    expect(page.locator("#messages")).to_be_empty()
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    assert not errors, errors
                    page.close()
                for mode in ("light", "dark"):
                    phone = browser.new_page(viewport={"width": 390, "height": 844}, color_scheme=mode)
                    expected = "rgb(16, 39, 32)" if mode == "dark" else "rgb(243, 240, 231)"
                    for path in ("index.html", "review.html", "workbench.html", "assistant.html", "costs.html",
                                 "reports/index.html", "reports/2026-12-24/index.html"):
                        response = phone.goto(f"{base}/{path}")
                        assert response.ok, path
                        expect(phone.locator(".masthead nav a")).to_have_text(["每日情报", "产业情报工作台", "历史归档"])
                        expect(phone.locator("footer").get_by_role("link", name="系统与成本中心")).to_be_visible()
                        expect(phone.locator("html")).to_have_attribute("data-theme", mode)
                        assert phone.evaluate("getComputedStyle(document.body).backgroundColor") == expected, path
                        assert phone.evaluate("document.documentElement.scrollWidth <= innerWidth"), path
                    response = phone.goto(f"{base}/reports/2026-12-01/index.html")
                    assert response.ok
                    expect(phone.get_by_role("heading", name="每日投资·科技·能源简报", exact=True)).to_be_visible()
                    expect(phone.get_by_role("navigation", name="站点导航").get_by_role("link")).to_have_text(["每日情报", "产业情报工作台", "历史归档"])
                    expect(phone.locator("footer").get_by_role("link", name="系统与成本中心")).to_be_visible()
                    phone.close()
                browser.close()
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
