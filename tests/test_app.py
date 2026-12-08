"""Tests de l'interface Streamlit."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from tripdata.payment import PaymentType
from tripdata.prepare import prepare

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def run_app(monkeypatch, data_path, payment_env=None) -> AppTest:
    monkeypatch.setenv("TRIPS_DATA", str(data_path))
    if payment_env:
        monkeypatch.setenv("PAYMENT_TYPE", payment_env)
    else:
        monkeypatch.delenv("PAYMENT_TYPE", raising=False)
    at = AppTest.from_file(APP_PATH, default_timeout=30)
    at.run()
    return at


@pytest.fixture
def card_parquet(raw_parquet, tmp_path):
    out = tmp_path / "trips.parquet"
    prepare(raw_parquet, out, PaymentType.CARTE)
    return out


def test_dashboard_card(monkeypatch, card_parquet):
    at = run_app(monkeypatch, card_parquet)
    assert not at.exception
    assert "Carte bancaire" in at.title[0].value
    assert at.metric[0].value == "3"
    assert at.metric[4].value == "20%"


def test_dashboard_cash_hides_tips(monkeypatch, raw_parquet, tmp_path):
    out = tmp_path / "cash.parquet"
    prepare(raw_parquet, out, PaymentType.ESPECES)
    at = run_app(monkeypatch, out, payment_env="especes")
    assert not at.exception
    assert "Espèces" in at.title[0].value
    assert at.metric[4].value == "non enregistré"


def test_missing_data(monkeypatch, tmp_path):
    at = run_app(monkeypatch, tmp_path / "absent.parquet")
    assert "introuvables" in at.error[0].value
