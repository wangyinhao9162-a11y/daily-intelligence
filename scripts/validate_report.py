#!/usr/bin/env python3
"""Confirm a complete edition and its local site links without network access."""
import argparse
import json
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

BASE = Path(__file__).resolve().parent.parent


class PageLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        attr = {"a": "href", "link": "href", "script": "src"}.get(tag)
        if attr and attrs.get(attr):
            self.links.append(attrs[attr])


def validate_links(path):
    page = PageLinks()
    page.feed(path.read_text(encoding="utf-8"))
    for link in page.links:
        url = urlsplit(link)
        if url.scheme or url.netloc:
            continue
        if url.path:
            target = path.parent / unquote(url.path)
            if not target.exists():
                raise ValueError(f"链接目标不存在 {path.relative_to(BASE)} → {link}")
        elif url.fragment and unquote(url.fragment) not in page.ids:
            raise ValueError(f"页内锚点不存在 {path.relative_to(BASE)} → {link}")


def validate(edition):
    folder = BASE / "reports" / edition
    report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
    research_only = report.get("generation", {}).get("status") == "research_only"
    if report["report_date"] != edition or (not report["news_items"] and not research_only):
        raise ValueError("简报缺少有效的日期或情报")
    if not (folder / "report.md").stat().st_size:
        raise ValueError("缺少 Markdown 简报")
    if report.get("research"):
        if not all(report["research"].get(key) for key in ("title", "finding", "buyer", "reuse", "gap", "next_check", "risk")):
            raise ValueError("缺少专项研究的核心字段")
        manifest = json.loads((folder / "sources.json").read_text(encoding="utf-8"))
        ids = {source["id"] for source in manifest["sources"]}
        for key in ("news_items", "opportunities", "follow_up_items"):
            if any(row["source_id"] not in ids or not set(row.get("related_source_ids", [])) <= ids for row in report[key]):
                raise ValueError(f"{key} 中存在未归档信源")
        research_sources = set(report["research"]["source_ids"])
        market_sources = set((report.get("market") or {}).get("source_ids", []))
        if not (research_sources | market_sources) <= ids:
            raise ValueError("专项研究或市场数据中存在未归档信源")
    for path in (BASE / "index.html", BASE / "reports/index.html", folder / "index.html"):
        validate_links(path)
    print(f"通过简报校验 · {edition}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("edition", nargs="?", type=lambda value: date.fromisoformat(value).isoformat())
    args = parser.parse_args()
    latest = max(path.parent.name for path in (BASE / "reports").glob("*/report.json"))
    validate(args.edition or latest)
