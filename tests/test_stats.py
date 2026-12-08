import pytest

from budget.models import Budget, Category
from budget.stats import (
    average_monthly_expenses,
    check_budgets,
    expenses_by_category,
    summarize_by_month,
    top_expenses,
)


def test_summarize_by_month(sample_transactions):
    summaries = summarize_by_month(sample_transactions)
    assert [s.month for s in summaries] == ["2026-09", "2026-10", "2026-11"]
    sept = summaries[0]
    assert sept.income == 2450.0
    assert sept.expenses == pytest.approx(-918.69)
    assert sept.balance == pytest.approx(1531.31)
    assert sept.savings_rate == pytest.approx(0.625, abs=0.01)


def test_savings_rate_without_income(sample_transactions):
    nov = summarize_by_month(sample_transactions)[-1]
    assert nov.savings_rate == 0.0


def test_expenses_by_category(sample_transactions):
    result = expenses_by_category(sample_transactions, "2026-10")
    assert list(result) == [Category.LOGEMENT, Category.ALIMENTATION, Category.ABONNEMENTS]
    assert result[Category.ALIMENTATION] == 240.0


def test_check_budgets_levels(sample_transactions):
    budgets = [
        Budget(Category.ALIMENTATION, 200),
        Budget(Category.ABONNEMENTS, 15),
        Budget(Category.LOISIRS, 100),
    ]
    alerts = {a.category: a for a in check_budgets(sample_transactions, budgets, "2026-10")}
    assert alerts[Category.ALIMENTATION].level == "over"
    assert alerts[Category.ABONNEMENTS].level == "warning"
    assert alerts[Category.LOISIRS].level == "ok"
    assert "dépassé de 40.00" in alerts[Category.ALIMENTATION].message


def test_top_expenses(sample_transactions):
    top = top_expenses(sample_transactions, n=2)
    assert [t.amount for t in top] == [-820.0, -820.0]


def test_average_monthly_expenses_empty():
    assert average_monthly_expenses([]) == 0.0
