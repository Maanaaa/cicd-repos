import pytest

from budget.categorizer import Categorizer
from budget.models import Category, Transaction


@pytest.fixture
def categorizer():
    return Categorizer()


@pytest.mark.parametrize(
    "label, amount, expected",
    [
        ("CB CARREFOUR MARKET", -45.0, Category.ALIMENTATION),
        ("PRLV NETFLIX.COM", -13.49, Category.ABONNEMENTS),
        ("CB SNCF INTERNET", -60.0, Category.TRANSPORT),
        ("CB PHARMACIE CENTRALE", -12.0, Category.SANTE),
        ("VIREMENT EMPLOYEUR SALAIRE", 2450.0, Category.SALAIRE),
        ("CB BOUTIQUE INCONNUE", -20.0, Category.AUTRE),
    ],
)
def test_guess(categorizer, label, amount, expected):
    assert categorizer.guess(label, amount) == expected


def test_guess_ignores_accents(categorizer):
    assert categorizer.guess("CB PÉAGE A7", -8.0) == Category.TRANSPORT


def test_big_unknown_income_is_salary(categorizer):
    assert categorizer.guess("VIR SEPA SOCIETE X", 1800.0) == Category.SALAIRE


def test_apply_keeps_existing_category(categorizer, sample_transactions):
    tx = sample_transactions[3]
    tx.category = Category.LOISIRS
    categorizer.apply([tx])
    assert tx.category == Category.LOISIRS
