"""Exercise the published design and calculators at desktop and phone widths."""
from functools import partial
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
                browser = browser_api.chromium.launch()
                for width in (1440, 390):
                    page = browser.new_page(viewport={"width": width, "height": 920})
                    errors = []
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto(f"{base}/")
                    expect(page.get_by_role("heading", level=1)).to_be_visible()
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    latest = page.get_by_role("link", name="阅读完整简报 →")
                    latest_url = latest.get_attribute("href")
                    latest.click()
                    assert page.url.endswith(latest_url)
                    page.goto(f"{base}/{issue}")
                    expect(page.get_by_role("heading", name="电网一张图与计算推演", exact=True)).to_be_visible()
                    expect(page.locator(".market-board")).to_contain_text("18,996 亿")
                    expect(page.locator("#calc-software output[data-result=profit]")).to_have_text("212.5 万元")
                    page.get_by_role("button", name="保守", exact=True).click()
                    expect(page.locator("#calc-software output[data-result=profit]")).to_have_text("-161 万元")
                    page.get_by_role("button", name="虚拟电厂与台区储能", exact=True).click()
                    expect(page.locator("#calc-vpp output[data-result=payback]")).to_have_text("3.17 年")
                    page.locator("#calc-vpp input[name=calls]").fill("0")
                    expect(page.locator("#calc-vpp output[data-result=payback]")).to_have_text("无法回收")
                    page.get_by_role("button", name="速览", exact=True).click()
                    expect(page.locator("#calculator")).to_be_hidden()
                    page.get_by_role("link", name="打开测算", exact=True).click()
                    expect(page.locator("#calculator")).to_be_visible()
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    page.goto(f"{base}/reports/index.html")
                    page.get_by_role("searchbox").fill("2026-12-02")
                    expect(page.get_by_role("status")).to_have_text("显示 1 期")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    assert not errors, errors
                    page.close()
                browser.close()
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
