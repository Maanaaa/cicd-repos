import pytest

from tripdata.payment import PaymentType


def test_from_slug():
    assert PaymentType.from_slug("carte") is PaymentType.CARTE
    assert PaymentType.from_slug(" Especes ") is PaymentType.ESPECES


def test_from_slug_invalid():
    with pytest.raises(ValueError, match="attendu"):
        PaymentType.from_slug("bitcoin")


def test_from_code():
    assert PaymentType.from_code(2) is PaymentType.ESPECES
    assert PaymentType.from_code(42) is PaymentType.INCONNU


def test_tips_only_recorded_for_card():
    assert PaymentType.CARTE.tips_recorded
    assert not PaymentType.ESPECES.tips_recorded
