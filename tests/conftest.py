from datetime import date

import pytest

from budget.models import Category, Transaction


@pytest.fixture
def sample_transactions() -> list[Transaction]:
    return [
        Transaction(date(2026, 9, 1), "VIREMENT EMPLOYEUR SALAIRE", 2450.0, Category.SALAIRE),
        Transaction(date(2026, 9, 3), "PRLV LOYER", -820.0, Category.LOGEMENT),
        Transaction(date(2026, 9, 8), "PRLV NETFLIX.COM", -13.49, Category.ABONNEMENTS),
        Transaction(date(2026, 9, 12), "CB CARREFOUR", -85.20, Category.ALIMENTATION),
        Transaction(date(2026, 10, 1), "VIREMENT EMPLOYEUR SALAIRE", 2450.0, Category.SALAIRE),
        Transaction(date(2026, 10, 3), "PRLV LOYER", -820.0, Category.LOGEMENT),
        Transaction(date(2026, 10, 8), "PRLV NETFLIX.COM", -13.49, Category.ABONNEMENTS),
        Transaction(date(2026, 10, 15), "CB CARREFOUR", -240.0, Category.ALIMENTATION),
        Transaction(date(2026, 11, 8), "PRLV NETFLIX.COM", -13.49, Category.ABONNEMENTS),
    ]
