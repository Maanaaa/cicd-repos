"""Export des transactions."""

from __future__ import annotations

import csv
import io
import json

from budget.models import Transaction

CSV_HEADERS = ["date", "libelle", "montant", "categorie", "tags"]


def to_csv(transactions: list[Transaction]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";")
    writer.writerow(CSV_HEADERS)
    for t in transactions:
        writer.writerow([
            t.date.strftime("%d/%m/%Y"),
            t.label,
            f"{t.amount:.2f}".replace(".", ","),
            t.category.value,
            "|".join(t.tags),
        ])
    return buffer.getvalue()


def to_json(transactions: list[Transaction]) -> str:
    data = []
    for t in transactions:
        data.append({
            "date": t.date.isoformat(),
            "label": t.label,
            "amount": t.amount,
            "category": t.category.value,
            "tags": t.tags,
        })
    return json.dumps(data, ensure_ascii=False, indent=2)
