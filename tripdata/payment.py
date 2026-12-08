"""Moyens de paiement des courses (codes du dictionnaire de données TLC)."""

from __future__ import annotations

from enum import Enum


class PaymentType(Enum):
    FLEX = (0, "flex", "Flex Fare")
    CARTE = (1, "carte", "Carte bancaire")
    ESPECES = (2, "especes", "Espèces")
    GRATUIT = (3, "gratuit", "Gratuit")
    LITIGE = (4, "litige", "Litige")
    INCONNU = (5, "inconnu", "Inconnu")
    ANNULE = (6, "annule", "Course annulée")

    def __init__(self, code: int, slug: str, label: str):
        self.code = code
        self.slug = slug
        self.label = label

    @classmethod
    def from_slug(cls, slug: str) -> "PaymentType":
        for p in cls:
            if p.slug == slug.strip().lower():
                return p
        valid = ", ".join(p.slug for p in cls)
        raise ValueError(f"Moyen de paiement inconnu : {slug!r} (attendu : {valid})")

    @classmethod
    def from_code(cls, code: int) -> "PaymentType":
        for p in cls:
            if p.code == code:
                return p
        return cls.INCONNU

    @property
    def tips_recorded(self) -> bool:
        """Les pourboires ne sont enregistrés que pour les paiements par carte."""
        return self is PaymentType.CARTE
