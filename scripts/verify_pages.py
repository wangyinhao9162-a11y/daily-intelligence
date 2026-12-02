"""Verify branch-mode Pages delivery and request a rebuild when it is stale."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def live_report(site, expected, attempt):
    try:
        query = urlencode({"run": os.environ["GITHUB_RUN_ID"], "check": attempt, "at": time.time_ns()})
        home = Request(f"{site}/index.html?{query}", headers={"Cache-Control": "no-cache"})
        with urlopen(home, timeout=8) as response:
            html = response.read().decode("utf-8")
        if f'data-edition="{expected[0]}" data-generated-at="{expected[1]}"' not in html:
            return False
        report = Request(f"{site}/reports/{expected[0]}/report.json?{query}", headers={"Cache-Control": "no-cache"})
        with urlopen(report, timeout=8) as response:
            actual = json.load(response)
        return (actual.get("report_date"), actual.get("generated_at")) == expected
    except (OSError, ValueError, AttributeError):
        return False


def main(edition):
    repository = os.environ["GITHUB_REPOSITORY"]
    local = json.loads(Path(f"reports/{edition}/report.json").read_text(encoding="utf-8"))
    expected = (local["report_date"], local["generated_at"])
    site = subprocess.run(["gh", "api", f"repos/{repository}/pages", "--jq", ".html_url"],
                          check=True, capture_output=True, text=True).stdout.strip()
    if not site.startswith("https://"):
        raise SystemExit("GitHub Pages URL unavailable")
    site = site.rstrip("/")
    for attempt in range(18):
        if live_report(site, expected, attempt):
            print(f"已核对线上简报 {expected[0]} · {site}")
            summary = os.getenv("GITHUB_STEP_SUMMARY")
            if summary:
                with open(summary, "a", encoding="utf-8") as output:
                    output.write(f"已核对 GitHub Pages 上线 · [{edition}]({site})\n")
            return
        if attempt == 3:
            print("简报已入库，线上尚未更新，尝试请求 Pages 重新构建", flush=True)
            result = subprocess.run(["gh", "api", "--method", "POST", f"repos/{repository}/pages/builds"],
                                    capture_output=True, text=True)
            if result.returncode:
                print(f"::warning::Pages 重建请求未成功（gh 退出码 {result.returncode}），继续核对线上版本")
        if attempt < 17:
            time.sleep(8)
    raise SystemExit(f"Pages 暂未提供 {edition} 版本 · {site}")


if __name__ == "__main__":
    main(sys.argv[1])
