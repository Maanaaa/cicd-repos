"""Tests unitaires de la page vitrine Streamlit."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def run_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run()
    return at


def test_app_runs_without_exception():
    at = run_app()
    assert not at.exception


def test_title():
    at = run_app()
    assert at.title[0].value == "Sonar, la qualité du code en continu"


def test_sections():
    at = run_app()
    headers = [h.value for h in at.header]
    assert headers == [
        "Ce que Sonar détecte",
        "Comment ça marche",
        "La Quality Gate",
        "Configuration minimale",
    ]


def test_metrics():
    at = run_app()
    labels = [m.label for m in at.metric]
    assert labels == ["🐞 Bugs", "🔒 Vulnérabilités", "🧹 Code smells"]


def test_quality_gate_info():
    at = run_app()
    assert "Quality Gate échoue" in at.info[0].value


def test_config_snippet():
    at = run_app()
    assert at.code[0].value == "sonar.projectKey=cicd-repos"
