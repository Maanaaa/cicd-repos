"""Catégorisation automatique des transactions à partir de leur libellé."""

from __future__ import annotations

import re

from budget.models import Category, Transaction

DEFAULT_RULES: dict[Category, list[str]] = {
    Category.ALIMENTATION: ["carrefour", "leclerc", "auchan", "lidl", "monoprix", "boulangerie", "picard"],
    Category.LOGEMENT: ["loyer", "edf", "engie", "assurance habitation", "syndic"],
    Category.TRANSPORT: ["sncf", "ratp", "total", "uber", "blablacar", "peage", "essence"],
    Category.LOISIRS: ["fnac", "cinema", "decathlon", "steam", "restaurant", "bar "],
    Category.SANTE: ["pharmacie", "docteur", "dentiste", "mutuelle", "ameli"],
    Category.ABONNEMENTS: ["netflix", "spotify", "free mobile", "orange", "sfr", "deezer", "amazon prime"],
    Category.SALAIRE: ["salaire", "virement employeur", "paie"],
}


class Categorizer:
    def __init__(self, rules: dict[Category, list[str]] | None = None):
        self.rules = rules if rules is not None else DEFAULT_RULES
        self._patterns = {
            cat: re.compile("|".join(re.escape(k) for k in keywords), re.IGNORECASE)
            for cat, keywords in self.rules.items()
            if keywords
        }

    def guess(self, label: str, amount: float) -> Category:
        normalized = _normalize(label)
        for cat, pattern in self._patterns.items():
            if pattern.search(normalized):
                # un "salaire" négatif est sûrement un remboursement mal libellé
                if cat == Category.SALAIRE and amount < 0:
                    continue
                return cat
        if amount > 0:
            return Category.SALAIRE if amount > 1000 else Category.AUTRE
        return Category.AUTRE

    def apply(self, transactions: list[Transaction]) -> list[Transaction]:
        for t in transactions:
            if t.category == Category.AUTRE:
                t.category = self.guess(t.label, t.amount)
        return transactions

    def add_keyword(self, category: Category, keyword: str) -> None:
        self.rules.setdefault(category, []).append(keyword.lower())
        self.__init__(self.rules)


def _normalize(label: str) -> str:
    replacements = {"é": "e", "è": "e", "ê": "e", "à": "a", "ç": "c", "ô": "o"}
    label = label.lower()
    for src, dst in replacements.items():
        label = label.replace(src, dst)
    return re.sub(r"\s+", " ", label).strip()
