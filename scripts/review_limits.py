"""Fail-closed configuration for automatic OpenAI review."""
import os
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation


@dataclass(frozen=True)
class ReviewLimits:
    model: str
    budget: Decimal
    articles: int
    input_tokens: int
    output_tokens: int
    calls: int


def openai_partitions(price):
    total, review, consultation = (Decimal(str(price[k])) for k in
                                  ("daily_total_usd","daily_review_usd","daily_chat_usd"))
    if not all(n.is_finite() and n > 0 for n in (total, review, consultation)) or total > Decimal("0.05") or review + consultation > total:
        raise ValueError("Invalid shared OpenAI budget")
    return total, review, consultation


def review_limits(price):
    _, review, _ = openai_partitions(price)
    budget = Decimal(os.getenv("OPENAI_DAILY_BUDGET_USD") or str(price["daily_review_usd"]))
    articles = int(os.getenv("OPENAI_MAX_DAILY_ARTICLES") or 8)
    input_tokens = int(os.getenv("OPENAI_MAX_INPUT_TOKENS") or 24000)
    output_tokens = int(os.getenv("OPENAI_MAX_OUTPUT_TOKENS") or 3000)
    calls = int(os.getenv("OPENAI_MAX_DAILY_CALLS") or 2)
    model = os.getenv("OPENAI_REVIEW_MODEL") or price["model"]
    if not budget.is_finite() or not 0 < budget <= review:
        raise ValueError("Invalid review budget")
    if not (1 <= articles <= 8 and 1 <= calls <= 20 and 1 <= input_tokens <= price["context"] and 1 <= output_tokens <= 128000):
        raise ValueError("Invalid review limits")
    if model != price["model"]:
        raise ValueError("Review model requires a verified price entry")
    return ReviewLimits(model, budget, articles, input_tokens, output_tokens, calls)


CONFIG_ERRORS = (KeyError, TypeError, ValueError, InvalidOperation)
