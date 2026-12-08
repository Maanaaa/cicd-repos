"""Import de relevés bancaires au format CSV.

Les banques françaises exportent des formats assez variés : séparateur `;` ou `,`,
montants avec virgule décimale, colonnes débit/crédit séparées, dates en jj/mm/aaaa...
"""

from __future__ import annotations

import csv
import io
from datetime import date, datetime

from budget.models import Category, Transaction

DATE_FORMATS = ["%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%y"]

DATE_COLUMNS = ["date", "date operation", "date opération", "date de valeur"]
LABEL_COLUMNS = ["libelle", "libellé", "label", "description", "intitule"]
AMOUNT_COLUMNS = ["montant", "amount", "valeur"]
DEBIT_COLUMNS = ["debit", "débit"]
CREDIT_COLUMNS = ["credit", "crédit"]


class ImportError_(Exception):
    """Erreur levée quand un fichier ne peut pas être importé."""


def parse_date(value: str) -> date:
    value = value.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    raise ImportError_(f"Date illisible : {value!r}")


def parse_amount(value: str) -> float:
    if value is None:
        return 0.0
    cleaned = value.strip().replace(" ", "").replace(" ", "").replace("€", "")
    if cleaned == "":
        return 0.0
    if "," in cleaned and "." in cleaned:
        # format 1.234,56
        cleaned = cleaned.replace(".", "").replace(",", ".")
    else:
        cleaned = cleaned.replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        raise ImportError_(f"Montant illisible : {value!r}")


def _detect_delimiter(sample: str) -> str:
    try:
        return csv.Sniffer().sniff(sample, delimiters=";,\t").delimiter
    except csv.Error:
        return ";"


def _find_column(headers: list[str], candidates: list[str]) -> str | None:
    lowered = {h.strip().lower(): h for h in headers}
    for c in candidates:
        if c in lowered:
            return lowered[c]
    return None


def read_csv(content: str) -> tuple[list[Transaction], list[str]]:
    """Lit un CSV et renvoie les transactions valides et la liste des erreurs."""
    if not content.strip():
        raise ImportError_("Fichier vide")

    delimiter = _detect_delimiter(content[:2048])
    reader = csv.DictReader(io.StringIO(content), delimiter=delimiter)
    headers = reader.fieldnames or []

    date_col = _find_column(headers, DATE_COLUMNS)
    label_col = _find_column(headers, LABEL_COLUMNS)
    amount_col = _find_column(headers, AMOUNT_COLUMNS)
    debit_col = _find_column(headers, DEBIT_COLUMNS)
    credit_col = _find_column(headers, CREDIT_COLUMNS)
    category_col = _find_column(headers, ["categorie", "catégorie", "category"])

    if date_col is None or label_col is None:
        raise ImportError_("Colonnes date / libellé introuvables")
    if amount_col is None and (debit_col is None and credit_col is None):
        raise ImportError_("Aucune colonne de montant trouvée")

    transactions: list[Transaction] = []
    errors: list[str] = []
    for line_no, row in enumerate(reader, start=2):
        try:
            if not row.get(date_col):
                continue
            d = parse_date(row[date_col])
            label = (row.get(label_col) or "").strip()
            if amount_col:
                amount = parse_amount(row[amount_col])
            else:
                debit = parse_amount(row.get(debit_col) or "") if debit_col else 0.0
                credit = parse_amount(row.get(credit_col) or "") if credit_col else 0.0
                if debit > 0:
                    debit = -debit
                amount = credit + debit
            if amount == 0:
                errors.append(f"Ligne {line_no} : montant nul, ignorée")
                continue
            category = Category.AUTRE
            if category_col and row.get(category_col):
                category = Category.from_label(row[category_col])
            transactions.append(Transaction(date=d, label=label, amount=amount, category=category))
        except ImportError_ as e:
            errors.append(f"Ligne {line_no} : {e}")
        except Exception as e:
            errors.append(f"Ligne {line_no} : erreur inattendue ({e})")

    return transactions, errors


def read_csv_bytes(data: bytes) -> tuple[list[Transaction], list[str]]:
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            return read_csv(data.decode(encoding))
        except UnicodeDecodeError:
            continue
    raise ImportError_("Encodage du fichier non reconnu")
