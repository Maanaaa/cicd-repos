"""Tests de l'interface Streamlit."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("BUDGETLY_DB", str(tmp_path / "test.db"))
    at = AppTest.from_file(APP_PATH, default_timeout=10)
    at.run()
    return at


def test_app_starts_on_dashboard(app):
    assert not app.exception
    assert app.title[0].value == "Tableau de bord"
    assert "Aucune transaction" in app.info[0].value


def test_navigation(app):
    for page in ["Transactions", "Import", "Budgets", "Paramètres"]:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception
        assert app.title[0].value.startswith(page if page != "Import" else "Import")


def test_import_sample_then_dashboard(app):
    app.sidebar.radio[0].set_value("Import").run()
    app.button[0].click().run()
    assert not app.exception
    assert "importée(s)" in app.success[0].value

    app.sidebar.radio[0].set_value("Tableau de bord").run()
    assert not app.exception
    assert len(app.metric) == 4
