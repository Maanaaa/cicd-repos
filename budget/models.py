"""Modèles de données de l'application."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum


class Category(str, Enum):
    ALIMENTATION = "Alimentation"
    LOGEMENT = "Logement"
    TRANSPORT = "Transport"
    LOISIRS = "Loisirs"
    SANTE = "Santé"
    ABONNEMENTS = "Abonnements"
    SALAIRE = "Salaire"
    AUTRE = "Autre"

    @classmethod
    def from_label(cls, label: str) -> "Category":
        for cat in cls:
            if cat.value.lower() == label.strip().lower():
                return cat
        return cls.AUTRE


@dataclass
class Transaction:
    date: date
    label: str
    amount: float
    category: Category = Category.AUTRE
    id: int | None = None
    tags: list[str] = field(default_factory=list)

    @property
    def is_expense(self) -> bool:
        return self.amount < 0

    @property
    def month(self) -> str:
        return self.date.strftime("%Y-%m")


@dataclass
class Budget:
    category: Category
    monthly_limit: float

    def remaining(self, spent: float) -> float:
        return self.monthly_limit - spent

    def usage_ratio(self, spent: float) -> float:
        if self.monthly_limit <= 0:
            return 0.0
        return spent / self.monthly_limit
