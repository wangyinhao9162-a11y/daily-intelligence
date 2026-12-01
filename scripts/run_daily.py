#!/usr/bin/env python3
"""
每日投资·科技·能源产业情报研究系统 V4.1 - 自动化执行入口
用于 GitHub Actions 每日北京时间 09:00 定时运行（也可本地手动执行）。
"""
import json
import os
import shutil
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
TZ_SH = timezone(timedelta(hours=8))


def main() -> None:
    now_sh = datetime.now(TZ_SH)
    today_str = now_sh.strftime("%Y-%m-%d")
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()

    report_dir = BASE_DIR / "reports" / today_str
    report_dir.mkdir(parents=True, exist_ok=True)
    assets_dir = report_dir / "assets"
    assets_dir.mkdir(exist_ok=True)

    vendor_echarts = BASE_DIR / "templates" / "vendor" / "echarts.min.js"
    if vendor_echarts.exists() and not (assets_dir / "echarts.min.js").exists():
        shutil.copy2(vendor_echarts, assets_dir / "echarts.min.js")

    if not api_key:
        print(f"[{today_str}] GEMINI_API_KEY 未设置，跳过在线生成，保持现有归档。")
        return

    try:
        from google import genai
        from google.genai import types
    except ImportError:
        print("请先安装 google-genai: pip install google-genai")
        return

    client = genai.Client(api_key=api_key)
    db_path = BASE_DIR / "data" / "intelligence.db"
    recent_titles = []
    if db_path.exists():
        with sqlite3.connect(db_path) as conn:
            rows = conn.execute(
                "SELECT title FROM news_items ORDER BY report_date DESC LIMIT 20"
            ).fetchall()
            recent_titles = [r[0] for r in rows]

    prompt = (
        f"今天是北京时间 {today_str}。请作为产业情报研究助手，使用联网搜索检索最近24小时内"
        f"（必要时放宽至48小时）最具研究价值的5条真实新闻，均匀覆盖：A股市场与宏观、AI与开源生态、"
        f"电网一张图与数字化、虚拟电厂与新型电力系统。避免与以下历史新闻重复：{recent_titles}。"
        f"严格返回合法 JSON，包含 executive_summary, news_items (title, domain, published_date, "
        f"source_name, source_url, info_tag, summary, key_metrics) 字段。"
    )

    resp = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())],
            temperature=0.2,
        ),
    )
    out_raw = report_dir / "raw_response.txt"
    out_raw.write_text(resp.text or "", encoding="utf-8")
    print(f"[{today_str}] 已完成每日情报检索并写入 {out_raw}")


if __name__ == "__main__":
    main()
