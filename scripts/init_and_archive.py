#!/usr/bin/env python3
import hashlib
import json
import sqlite3
from pathlib import Path

BASE_DIR = Path("/home/antigravity/daily-intelligence")
DB_PATH = BASE_DIR / "data" / "intelligence.db"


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


def archive_report(report_date: str) -> None:
    report_file = BASE_DIR / "reports" / report_date / "report.json"
    data = json.loads(report_file.read_text(encoding="utf-8"))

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
    print(f"Archived {report_date} to {DB_PATH} successfully.")


if __name__ == "__main__":
    archive_report("2026-12-01")
