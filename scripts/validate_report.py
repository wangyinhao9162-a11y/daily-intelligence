#!/usr/bin/env python3
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

REPORT_DATE = sys.argv[1] if len(sys.argv) > 1 else "2026-12-01"
HTML_PATH = Path(f"/home/antigravity/daily-intelligence/reports/{REPORT_DATE}/index.html")
ARTIFACT_PATH = Path(
    "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/"
    "a0ec2ef2-b62e-4568-ac10-0919beb15c24/daily_intelligence_2026-12-01.html"
)
LOG_PATH = Path(f"/home/antigravity/daily-intelligence/logs/validate_{REPORT_DATE}.log")


def check_file(p_obj, target: Path, label: str) -> list[str]:
    errors = []
    lines = [f"=== Checking {label}: {target} ==="]
    browser = p_obj.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    page = context.new_page()
    page.route("http://**", lambda route: route.abort())
    page.route("https://**", lambda route: route.abort())

    page.on("console", lambda msg: errors.append(f"[{label}] CONSOLE {msg.type}: {msg.text}") if msg.type == "error" else None)
    page.on("pageerror", lambda err: errors.append(f"[{label}] PAGEERROR: {err}"))

    page.goto(target.as_uri(), wait_until="load")
    page.wait_for_timeout(500)

    overflow_desktop = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
    canvases = page.locator("canvas").count()
    canvas_sizes = page.evaluate(
        "Array.from(document.querySelectorAll('canvas')).map(c => ({w: c.width, h: c.height}))"
    )
    svgs = page.locator(".svg-wrap svg").count()

    # 1. Verify unified turnover figure & no contradictory wording
    body_text = page.locator("body").inner_text()
    has_18996 = "18,996" in body_text
    no_19005 = "19,005" not in body_text
    no_190wan = "1.90万亿" not in body_text and "1.90 万亿" not in body_text

    # 2. Verify opportunity counts on filter buttons
    btn_all_txt = page.locator('#opp-filter-bar button[data-tier="ALL"]').inner_text()
    btn_a_txt = page.locator('#opp-filter-bar button[data-tier="A类"]').inner_text()

    # 3. Verify calculator: base (with arbitrage), toggle arbitrage off, optimistic, negative payback
    base_payback = page.locator("#out-payback").inner_text()
    base_arb = page.locator("#out-arb").inner_text()
    page.locator("#chk-arb").uncheck()
    page.wait_for_timeout(150)
    no_arb_payback = page.locator("#out-payback").inner_text()
    no_arb_val = page.locator("#out-arb").inner_text()

    page.locator("#n-calls").fill("1")
    page.locator("#n-calls").dispatch_event("input")
    page.wait_for_timeout(150)
    neg_payback = page.locator("#out-payback").inner_text()

    # 4. Verify 30s / 3m / 15m reading modes
    page.get_by_role("button", name="30秒速览").click()
    page.wait_for_timeout(100)
    s06_collapsed_30s = page.locator("#sec-06").evaluate("el => el.classList.contains('is-collapsed')")
    s02_open_30s = not page.locator("#sec-02").evaluate("el => el.classList.contains('is-collapsed')")
    # Click sec-06 header to individually expand in 30s mode
    page.locator("#sec-06 .sec-head").click()
    page.wait_for_timeout(100)
    s06_expanded_after_click = not page.locator("#sec-06").evaluate("el => el.classList.contains('is-collapsed')")

    page.get_by_role("button", name="3分钟精华").click()
    page.wait_for_timeout(100)
    s05_open_3m = not page.locator("#sec-05").evaluate("el => el.classList.contains('is-collapsed')")
    s07_collapsed_3m = page.locator("#sec-07").evaluate("el => el.classList.contains('is-collapsed')")

    page.get_by_role("button", name="15分钟深度").click()
    page.wait_for_timeout(150)

    # 5. Mobile viewport check
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(300)
    overflow_mobile = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")

    browser.close()

    lines.extend([
        f"Desktop overflow: {overflow_desktop}, Mobile overflow: {overflow_mobile}",
        f"Unified 18,996: {has_18996}, No 19,005: {no_19005}, No 1.90万亿: {no_190wan}",
        f"Opp buttons: '{btn_all_txt}' | '{btn_a_txt}'",
        f"ECharts ({canvases}): {canvas_sizes}, SVGs: {svgs}",
        f"Calc -> base payback: {base_payback} (arb: {base_arb}), arb off: {no_arb_payback} ({no_arb_val}), calls=1: {neg_payback}",
        f"Modes -> 30s(sec02={s02_open_30s}, sec06_col={s06_collapsed_30s}, click_open={s06_expanded_after_click}), 3m(sec05={s05_open_3m}, sec07_col={s07_collapsed_3m})",
        f"Errors ({len(errors)}): {errors}",
    ])
    print("\n".join(lines))

    if (
        errors or overflow_desktop or overflow_mobile or not has_18996 or not no_19005 or not no_190wan
        or canvases < 5 or any(s["w"] == 0 or s["h"] == 0 for s in canvas_sizes)
        or "全部 (4)" not in btn_all_txt or "2" not in btn_a_txt
        or base_payback == no_arb_payback or neg_payback != "无法回收"
        or not s06_collapsed_30s or not s02_open_30s or not s06_expanded_after_click
        or not s05_open_3m or not s07_collapsed_3m
    ):
        raise RuntimeError(f"Validation failed for {label}")
    return lines


def main() -> None:
    all_lines = []
    with sync_playwright() as p:
        all_lines.extend(check_file(p, HTML_PATH, "Workspace HTML"))
        all_lines.extend(check_file(p, ARTIFACT_PATH, "Self-Contained Artifact HTML"))
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.write_text("\n".join(all_lines), encoding="utf-8")


if __name__ == "__main__":
    main()
