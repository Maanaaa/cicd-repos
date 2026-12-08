"""Calculs statistiques sur les transactions."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from budget.models import Budget, Category, Transaction

WARNING_THRESHOLD = 0.8


@dataclass
class MonthSummary:
    month: str
    income: float
    expenses: float

    @property
    def balance(self) -> float:
        return self.income + self.expenses

    @property
    def savings_rate(self) -> float:
        if self.income <= 0:
            return 0.0
        return self.balance / self.income


@dataclass
class BudgetAlert:
    category: Category
    spent: float
    limit: float
    level: str  # "ok", "warning", "over"

    @property
    def message(self) -> str:
        if self.level == "over":
            return f"{self.category.value} : budget dépassé de {self.spent - self.limit:.2f} €"
        if self.level == "warning":
            return f"{self.category.value} : {self.spent / self.limit:.0%} du budget consommé"
        return f"{self.category.value} : OK"


def summarize_by_month(transactions: list[Transaction]) -> list[MonthSummary]:
    income: dict[str, float] = defaultdict(float)
    expenses: dict[str, float] = defaultdict(float)
    for t in transactions:
        if t.amount >= 0:
            income[t.month] += t.amount
        else:
            expenses[t.month] += t.amount
    months = sorted(set(income) | set(expenses))
    return [MonthSummary(m, round(income[m], 2), round(expenses[m], 2)) for m in months]


def expenses_by_category(transactions: list[Transaction], month: str | None = None) -> dict[Category, float]:
    totals: dict[Category, float] = defaultdict(float)
    for t in transactions:
        if month and t.month != month:
            continue
        if t.is_expense:
            totals[t.category] += -t.amount
    return {cat: round(v, 2) for cat, v in sorted(totals.items(), key=lambda kv: kv[1], reverse=True)}


def check_budgets(transactions: list[Transaction], budgets: list[Budget], month: str) -> list[BudgetAlert]:
    spent = expenses_by_category(transactions, month)
    alerts = []
    for b in budgets:
        s = spent.get(b.category, 0.0)
        ratio = b.usage_ratio(s)
        if ratio > 1:
            level = "over"
        elif ratio >= WARNING_THRESHOLD:
            level = "warning"
        else:
            level = "ok"
        alerts.append(BudgetAlert(b.category, s, b.monthly_limit, level))
    return alerts


def top_expenses(transactions: list[Transaction], n: int = 5, month: str | None = None) -> list[Transaction]:
    items = [t for t in transactions if t.is_expense and (month is None or t.month == month)]
    return sorted(items, key=lambda t: t.amount)[:n]


def recurring_expenses(transactions: list[Transaction], min_months: int = 3) -> list[tuple[str, float, int]]:
    """Détecte les dépenses récurrentes (même libellé, présent sur plusieurs mois).

    Renvoie une liste (libellé, montant moyen, nombre de mois).
    """
    by_label: dict[str, list[Transaction]] = defaultdict(list)
    for t in transactions:
        if t.is_expense:
            key = " ".join(t.label.lower().split()[:3])
            by_label[key].append(t)

    result = []
    for label, items in by_label.items():
        months = {t.month for t in items}
        if len(months) >= min_months:
            avg = sum(t.amount for t in items) / len(items)
            amounts = [t.amount for t in items]
            # on ne garde que les montants à peu près stables (±20 %)
            if max(amounts) != 0 and min(amounts) / max(amounts) <= 1.2 and max(amounts) / min(amounts) <= 1.2:
                result.append((label, round(avg, 2), len(months)))
    return sorted(result, key=lambda r: r[1])


def average_monthly_expenses(transactions: list[Transaction]) -> float:
    summaries = summarize_by_month(transactions)
    if not summaries:
        return 0.0
    return round(sum(s.expenses for s in summaries) / len(summaries), 2)
