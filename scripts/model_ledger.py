"""Persistent paid-request ledger. Reserve conservatively; settle provider-reported usage."""
import json
import math
import os
from decimal import Decimal
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from review_limits import review_limits, openai_partitions, CONFIG_ERRORS

ROOT = Path(__file__).resolve().parents[1]


class BudgetExceeded(RuntimeError):
    pass


def price_table():
    return json.loads((ROOT / 'config/models.json').read_text())


def cost_usd(price, input_tokens, cached_tokens, output_tokens):
    if not all(isinstance(x, int) and x >= 0 for x in (input_tokens, cached_tokens, output_tokens)) or cached_tokens > input_tokens:
        raise ValueError('invalid token usage')
    if any(type(price[k]) not in (int, float) or not math.isfinite(price[k]) or price[k] < 0 for k in ("input", "cached", "output")):
        raise ValueError("invalid model pricing")
    return ((input_tokens - cached_tokens) * price['input'] + cached_tokens * price['cached'] + output_tokens * price['output']) / 1_000_000


def record_review_completion(conn, day, complete):
    """Record the final-review checkpoint in the same transaction as the edition."""
    conn.execute("CREATE TABLE IF NOT EXISTS completed_reviews (day TEXT PRIMARY KEY)")
    if complete:
        conn.execute("INSERT OR IGNORE INTO completed_reviews(day) VALUES (?)", (day,))
    else:
        conn.execute("DELETE FROM completed_reviews WHERE day=?", (day,))


class Ledger:
    def __init__(self, path, now=None, *, enforce_clock=False):
        self.path = Path(path)
        self.enforce_clock = enforce_clock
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
        conn.execute('CREATE TABLE IF NOT EXISTS completed_reviews (day TEXT PRIMARY KEY)')
        return conn

    def reserve(self, provider, model, scenario, prompt, max_output):
        price = dict(price_table()[provider])
        for change in price.get('effective_rates', []):
            if self.now.date().isoformat() >= change['from']:
                price.update({key: change[key] for key in ('input', 'cached', 'output')})
        if price['model'] != model:
            raise BudgetExceeded('模型无已核对价格，暂停付费调用')
        input_bound = len(prompt.encode('utf-8')) + 512
        calls_limit = 20
        limit = Decimal(str(price.get('daily_usd', '0')))
        if provider == 'openai':
            if self.enforce_clock:
                wall = datetime.now(ZoneInfo('Asia/Shanghai'))
                if wall.date() != self.now.date() or (wall.hour == 23 and wall.minute >= 58):
                    raise BudgetExceeded('临近预算日切换，暂停付费调用')
            try:
                limits = review_limits(price)
                total_limit, _, consultation_limit = openai_partitions(price)
            except CONFIG_ERRORS:
                raise BudgetExceeded('审核价格或限制无效') from None
            if input_bound > limits.input_tokens or max_output > limits.output_tokens:
                raise BudgetExceeded('超过单次 Token 限额')
            if scenario not in ("review", "consultation"):
                raise BudgetExceeded("未知 OpenAI 预算场景")
            if scenario == "consultation" and os.getenv("OPENAI_CONSULTATION_ENABLED") != "true":
                raise BudgetExceeded("付费咨询未启用")
            limit = limits.budget if scenario == "review" else consultation_limit
            calls_limit = limits.calls
        reserve = cost_usd(price, input_bound, 0, max_output)
        price.update(input_bound=input_bound, output_bound=max_output)
        day = self.now.date().isoformat()
        request_id = uuid.uuid4().hex
        with self.connect() as conn:
            conn.execute('BEGIN IMMEDIATE')
            all_rows = conn.execute(
                'SELECT reserved_usd,cost_usd,status,scenario FROM model_usage WHERE day=? AND provider=?',
                (day, provider),
            ).fetchall()
            rows = [row for row in all_rows if row[3] == scenario]
            if provider == 'openai':
                if any(status != 'success' or cost is None or not math.isfinite(cost) or cost < 0 or cost > held for held, cost, status, _ in all_rows):
                    raise BudgetExceeded('存在未结算或异常请求')
                if scenario == "consultation":
                    complete = conn.execute("SELECT 1 FROM completed_reviews WHERE day=?", (day,)).fetchone()
                    if not complete or not any(row[3] == "review" for row in all_rows):
                        raise BudgetExceeded("自动审核及最终研判完成前，咨询暂停")
                total_spent = sum(Decimal(str(row[1])) for row in all_rows)
                if total_spent + Decimal(str(reserve)) > total_limit:
                    raise BudgetExceeded("OpenAI 每日总额度不足")
            spent = sum(Decimal(str(held if cost is None else cost)) for held, cost, _, _ in rows)
            if spent + Decimal(str(reserve)) > limit or len(rows) >= calls_limit:
                raise BudgetExceeded('每日模型额度不足')
            conn.execute('INSERT INTO model_usage VALUES (?, ?, ?, ?, ?, ?, NULL, NULL, NULL, ?, ?, NULL, ?)', (request_id, day, self.now.isoformat(), provider, model, scenario, json.dumps(price), reserve, 'reserved'))
        return request_id

    def finish(self, request_id, status, usage=None):
        with self.connect() as conn:
            if usage is None:
                conn.execute('UPDATE model_usage SET status=? WHERE id=? AND status=?', (status, request_id, 'reserved'))
                return
            provider, price_json = conn.execute('SELECT provider,price_json FROM model_usage WHERE id=?', (request_id,)).fetchone()
            price = json.loads(price_json)
            cost = cost_usd(price, *usage)
            if provider == 'openai' and (usage[0] > price['input_bound'] or usage[2] > price['output_bound']):
                status = 'usage_outside_bounds'
            conn.execute('UPDATE model_usage SET input_tokens=?, cached_tokens=?, output_tokens=?, cost_usd=?, status=? WHERE id=? AND status=?', (*usage, cost, status, request_id, 'reserved'))
            if status != "usage_outside_bounds":
                return cost
        raise BudgetExceeded("供应商用量超出请求边界")

    def rows(self):
        if not self.path.exists():
            return []
        with self.connect() as conn:
            conn.row_factory = sqlite3.Row
            return [dict(row) for row in conn.execute('SELECT * FROM model_usage ORDER BY requested_at DESC')]
