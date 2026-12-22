"""Deterministic financial parsing and analysis tools used by FinanceHelper."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from strands import tool

__all__ = [
    "Expense",
    "ExpenseAnalysis",
    "analysis_as_json",
    "analyze_expense_data",
    "analyze_expenses",
    "calculate_total",
    "categorize_expense",
    "format_money",
    "parse_expenses",
]


MONEY = Decimal("0.01")
EXPENSE_LINE = re.compile(
    r"^\s*(?:[-*]\s*)?(?P<name>[^:\n]+):\s*\$?\s*(?P<amount>\d+(?:[.,]\d{1,2})?)\s*$"
)


@dataclass(frozen=True)
class Expense:
    name: str
    amount: Decimal
    category: str


@dataclass(frozen=True)
class ExpenseAnalysis:
    transactions: tuple[Expense, ...]
    total: Decimal
    totals_by_category: dict[str, Decimal]
    patterns: dict[str, str | int]

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-safe, consistently rounded representation."""

        return {
            "transactions": [
                {
                    "name": expense.name,
                    "amount": format_money(expense.amount),
                    "category": expense.category,
                }
                for expense in self.transactions
            ],
            "total": format_money(self.total),
            "totals_by_category": {
                category: format_money(amount)
                for category, amount in sorted(self.totals_by_category.items())
            },
            "patterns": self.patterns,
        }


def format_money(amount: Decimal) -> str:
    return f"{amount.quantize(MONEY, rounding=ROUND_HALF_UP):.2f}"


def categorize_expense(name: str) -> str:
    """Assign a small, understandable category using deterministic rules."""

    normalized = name.casefold()
    if any(word in normalized for word in ("uber", "taxi", "bus", "train", "fuel")):
        return "Transport"
    if any(word in normalized for word in ("grocer", "supermarket", "market")):
        return "Groceries"
    if any(word in normalized for word in ("coffee", "restaurant", "cafe", "lunch", "dinner")):
        return "Food & Dining"
    return "Other"


def parse_expenses(expenses: str) -> tuple[Expense, ...]:
    """Parse ``Name: $amount`` lines from free-form text."""

    parsed: list[Expense] = []
    for raw_line in expenses.splitlines():
        match = EXPENSE_LINE.match(raw_line)
        if not match:
            continue
        name = match.group("name").strip()
        try:
            amount = Decimal(match.group("amount").replace(",", ".")).quantize(MONEY)
        except InvalidOperation as exc:
            raise ValueError(f"Invalid amount for expense '{name}'.") from exc
        parsed.append(Expense(name=name, amount=amount, category=categorize_expense(name)))

    if not parsed:
        raise ValueError("No expenses were found. Use one line per expense, for example 'Coffee: 5.50'.")
    return tuple(parsed)


def analyze_expenses(expenses: str) -> ExpenseAnalysis:
    """Calculate totals, categories, and simple spending patterns."""

    transactions = parse_expenses(expenses)
    total = sum((expense.amount for expense in transactions), start=Decimal("0.00"))
    totals_by_category: dict[str, Decimal] = {}
    for expense in transactions:
        totals_by_category[expense.category] = (
            totals_by_category.get(expense.category, Decimal("0.00")) + expense.amount
        )

    largest = max(transactions, key=lambda expense: expense.amount)
    top_category, top_category_amount = max(
        totals_by_category.items(), key=lambda item: item[1]
    )
    average = total / len(transactions)
    patterns: dict[str, str | int] = {
        "transaction_count": len(transactions),
        "average_expense": format_money(average),
        "largest_expense": f"{largest.name}: {format_money(largest.amount)}",
        "top_category": f"{top_category}: {format_money(top_category_amount)}",
    }
    return ExpenseAnalysis(
        transactions=transactions,
        total=total,
        totals_by_category=totals_by_category,
        patterns=patterns,
    )


def analysis_as_json(expenses: str) -> str:
    """Return deterministic financial analysis as structured JSON text."""

    return json.dumps(analyze_expenses(expenses).to_dict(), indent=2, sort_keys=True)


@tool
def calculate_total(amounts: list[float]) -> float:
    """Calculate the sum of financial amounts.

    Args:
        amounts: Expense amounts to add.

    Returns:
        The total rounded to two decimal places.
    """

    total = sum((Decimal(str(amount)) for amount in amounts), start=Decimal("0.00"))
    return float(total.quantize(MONEY, rounding=ROUND_HALF_UP))


@tool
def analyze_expense_data(expenses: str) -> str:
    """Analyze expense lines and return totals, categories, and patterns as JSON.

    Args:
        expenses: Free-form text containing one ``Name: amount`` expense per line.

    Returns:
        A structured JSON financial analysis.
    """

    return analysis_as_json(expenses)

