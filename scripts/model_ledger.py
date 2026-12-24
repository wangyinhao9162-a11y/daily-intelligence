"""Persistent paid-request ledger. Reserve conservatively; settle provider-reported usage."""
import json
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]


class BudgetExceeded(RuntimeError):
    pass


def price_table():
    return json.loads((ROOT / 'config/models.json').read_text())


def cost_usd(price, input_tokens, cached_tokens, output_tokens):
    if not all(isinstance(x, int) and x >= 0 for x in (input_tokens, cached_tokens, output_tokens)) or cached_tokens > input_tokens:
        raise ValueError('invalid token usage')
    return ((input_tokens - cached_tokens) * price['input'] + cached_tokens * price['cached'] + output_tokens * price['output']) / 1_000_000


class Ledger:
    def __init__(self, path, now=None):
        self.path = Path(path)
        self.now = now or datetime.now(ZoneInfo('Asia/Shanghai'))

    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path, timeout=10)
        conn.execute('''CREATE TABLE IF NOT EXISTS model_usage (
            id TEXT PRIMARY KEY, day TEXT NOT NULL, requested_at TEXT NOT NULL,
            provider TEXT NOT NULL, model TEXT NOT NULL, scenario TEXT NOT NULL,
            input_tokens INTEGER, cached_tokens INTEGER, output_tokens INTEGER,
            price_json TEXT NOT NULL, reserved_usd REAL NOT NULL, cost_usd REAL,
            status TEXT NOT NULL)''')
        conn.execute('CREATE INDEX IF NOT EXISTS model_usage_day ON model_usage(day, provider, scenario)')
        return conn

    def reserve(self, provider, model, scenario, prompt, max_output):
        price = dict(price_table()[provider])
        for change in price.get('effective_rates', []):
            if self.now.date().isoformat() >= change['from']:
                price.update({key: change[key] for key in ('input', 'cached', 'output')})
        if price['model'] != model:
            raise BudgetExceeded('模型无已核对价格，暂停付费调用')
        limit = price['daily_review_usd'] if provider == 'openai' else price['daily_usd']
        reserve = cost_usd(price, len(prompt.encode('utf-8')) + 512, 0, max_output)
        day = self.now.date().isoformat()
        request_id = uuid.uuid4().hex
        with self.connect() as conn:
            conn.execute('BEGIN IMMEDIATE')
            spent, calls = conn.execute('SELECT COALESCE(SUM(COALESCE(cost_usd,reserved_usd)),0), COUNT(*) FROM model_usage WHERE day=? AND provider=? AND scenario=?', (day, provider, scenario)).fetchone()
            if spent + reserve > limit or calls >= 20:
                raise BudgetExceeded('每日模型额度不足')
            conn.execute('INSERT INTO model_usage VALUES (?, ?, ?, ?, ?, ?, NULL, NULL, NULL, ?, ?, NULL, ?)', (request_id, day, self.now.isoformat(), provider, model, scenario, json.dumps(price), reserve, 'reserved'))
        return request_id

    def finish(self, request_id, status, usage=None):
        with self.connect() as conn:
            if usage is None:
                conn.execute('UPDATE model_usage SET status=? WHERE id=? AND status=?', (status, request_id, 'reserved'))
                return
            price_json, = conn.execute('SELECT price_json FROM model_usage WHERE id=?', (request_id,)).fetchone()
            cost = cost_usd(json.loads(price_json), *usage)
            conn.execute('UPDATE model_usage SET input_tokens=?, cached_tokens=?, output_tokens=?, cost_usd=?, status=? WHERE id=? AND status=?', (*usage, cost, status, request_id, 'reserved'))
            return cost

    def rows(self):
        if not self.path.exists():
            return []
        with self.connect() as conn:
            conn.row_factory = sqlite3.Row
            return [dict(row) for row in conn.execute('SELECT * FROM model_usage ORDER BY requested_at DESC')]
