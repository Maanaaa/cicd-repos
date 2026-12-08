from datetime import date

import pytest

from budget.importer import ImportError_, parse_amount, parse_date, read_csv, read_csv_bytes


@pytest.mark.parametrize(
    "value, expected",
    [
        ("12/03/2026", date(2026, 3, 12)),
        ("2026-03-12", date(2026, 3, 12)),
        ("12-03-2026", date(2026, 3, 12)),
        ("12/03/26", date(2026, 3, 12)),
    ],
)
def test_parse_date(value, expected):
    assert parse_date(value) == expected


def test_parse_date_invalid():
    with pytest.raises(ImportError_):
        parse_date("hier")


@pytest.mark.parametrize(
    "value, expected",
    [
        ("12,50", 12.5),
        ("-12.50", -12.5),
        ("1.234,56", 1234.56),
        ("1 234,56 €", 1234.56),
        ("", 0.0),
    ],
)
def test_parse_amount(value, expected):
    assert parse_amount(value) == pytest.approx(expected)


def test_parse_amount_invalid():
    with pytest.raises(ImportError_):
        parse_amount("douze")


def test_read_csv_amount_column():
    content = "Date;Libellé;Montant\n01/09/2026;CB LIDL;-23,40\n02/09/2026;SALAIRE;2000,00\n"
    transactions, errors = read_csv(content)
    assert errors == []
    assert len(transactions) == 2
    assert transactions[0].amount == pytest.approx(-23.4)
    assert transactions[1].date == date(2026, 9, 2)


def test_read_csv_debit_credit_columns():
    content = "Date;Libellé;Débit;Crédit\n01/09/2026;CB LIDL;23,40;\n02/09/2026;SALAIRE;;2000,00\n"
    transactions, _ = read_csv(content)
    assert [t.amount for t in transactions] == pytest.approx([-23.4, 2000.0])


def test_read_csv_comma_delimiter_and_category():
    content = "date,label,amount,category\n2026-09-01,Pharmacie,-12.5,Santé\n"
    transactions, _ = read_csv(content)
    assert transactions[0].category.value == "Santé"


def test_read_csv_reports_bad_lines():
    content = "Date;Libellé;Montant\n01/09/2026;OK;-10\nxx/09/2026;KO;-10\n03/09/2026;NUL;0\n"
    transactions, errors = read_csv(content)
    assert len(transactions) == 1
    assert len(errors) == 2


def test_read_csv_missing_columns():
    with pytest.raises(ImportError_):
        read_csv("foo;bar\n1;2\n")


def test_read_csv_empty():
    with pytest.raises(ImportError_):
        read_csv("   ")


def test_read_csv_bytes_latin1():
    content = "Date;Libellé;Montant\n01/09/2026;Café;-3,20\n".encode("latin-1")
    transactions, _ = read_csv_bytes(content)
    assert transactions[0].label == "Café"
