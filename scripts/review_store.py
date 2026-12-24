"""SQLite state for news review attempts, reused content and final edition decisions."""
import hashlib
import json
import sqlite3
from pathlib import Path

STATUS_LABELS = {'pending':'待审核','processing':'审核中','passed':'GPT 审核通过','warning':'待核验',
                 'conflict':'模型分歧','failed':'审核失败','manual_review':'待人工确认'}


def fingerprint(source):
    material = [source.get('url'), source.get('title'), source.get('published_at'),
                source.get('article_sha256') or source.get('article_excerpt') or source.get('excerpt')]
    return hashlib.sha256(json.dumps(material, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def init_review_db(conn):
    conn.executescript('''
    CREATE TABLE IF NOT EXISTS review_cache (
        fingerprint TEXT PRIMARY KEY, day TEXT NOT NULL, status TEXT NOT NULL, record_json TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS review_records (
        news_id TEXT PRIMARY KEY, report_date TEXT NOT NULL, fingerprint TEXT NOT NULL,
        status TEXT NOT NULL, record_json TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS review_records_date ON review_records(report_date,status);
    CREATE TABLE IF NOT EXISTS review_syntheses (
        fingerprint TEXT PRIMARY KEY, result_json TEXT NOT NULL
    );
    ''')


class ReviewStore:
    def __init__(self, db_path):
        self.path = Path(db_path)

    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path, timeout=10)
        init_review_db(conn)
        return conn

    def cached(self, key, day):
        if not self.path.exists():
            return None
        with self.connect() as conn:
            row = conn.execute('SELECT day,status,record_json FROM review_cache WHERE fingerprint=?', (key,)).fetchone()
        if row and (row[1] in ('passed','warning','conflict','manual_review') or row[0] == day):
            record = json.loads(row[2])
            if row[1] == 'processing':
                record.update(status='manual_review', error='上次审核中断，费用状态待核对')
            return record
        return None

    def claim(self, key, day, record, limit=8):
        with self.connect() as conn:
            conn.execute('BEGIN IMMEDIATE')
            row = conn.execute('SELECT day,status FROM review_cache WHERE fingerprint=?', (key,)).fetchone()
            if row and (row[1] in ('passed','warning','conflict','manual_review') or row[0] == day):
                return False
            count = conn.execute('SELECT COUNT(*) FROM review_cache WHERE day=?',(day,)).fetchone()[0]
            if count >= limit:
                return False
            serialized=json.dumps(record,ensure_ascii=False)
            conn.execute('INSERT OR REPLACE INTO review_cache VALUES (?,?,?,?)', (key,day,'processing',serialized))
            if record.get('news_id'):
                conn.execute('INSERT OR REPLACE INTO review_records VALUES (?,?,?,?,?)',(record['news_id'],day,key,'processing',serialized))
            return True

    def finish(self, key, day, record):
        with self.connect() as conn:
            serialized=json.dumps(record,ensure_ascii=False)
            conn.execute('INSERT OR REPLACE INTO review_cache VALUES (?,?,?,?)', (key,day,record['status'],serialized))
            if record.get('news_id'):
                conn.execute('INSERT OR REPLACE INTO review_records VALUES (?,?,?,?,?)',(record['news_id'],day,key,record['status'],serialized))

    def synthesis(self, key):
        if not self.path.exists():
            return None
        with self.connect() as conn:
            row = conn.execute('SELECT result_json FROM review_syntheses WHERE fingerprint=?',(key,)).fetchone()
        return json.loads(row[0]) if row else None

    def claim_synthesis(self, key):
        with self.connect() as conn:
            cursor = conn.execute('INSERT OR IGNORE INTO review_syntheses VALUES (?,?)',(key,json.dumps({'status':'processing'})))
            return cursor.rowcount == 1

    def save_synthesis(self, key, result):
        with self.connect() as conn:
            conn.execute('INSERT OR REPLACE INTO review_syntheses VALUES (?,?)',(key,json.dumps(result,ensure_ascii=False)))


def archive_reviews(conn, data):
    day = data['report_date']
    conn.execute('DELETE FROM review_records WHERE report_date=?',(day,))
    for item in data.get('evidence_reviews', []):
        if 'fingerprint' in item:
            conn.execute('INSERT INTO review_records VALUES (?,?,?,?,?)',(item['news_id'],day,item['fingerprint'],item['status'],json.dumps(item,ensure_ascii=False)))
