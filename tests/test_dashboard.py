"""Testes automatizados do Dashboard Streamlit (todas as 6 páginas e filtros)."""

from __future__ import annotations

from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "dashboard" / "app.py"

PAGES = [
    "Visão geral",
    "Clima",
    "Demanda",
    "Preços",
    "Análise estatística",
    "Inteligência de Mercado",
]


@pytest.mark.parametrize("page_name", PAGES)
def test_dashboard_all_pages_render_without_exception(page_name: str):
    at = AppTest.from_file(str(APP_PATH), default_timeout=20)
    at.run()
    assert not at.exception, f"Erro na carga inicial: {at.exception}"
    at.radio(key="nav_page").set_value(page_name).run()
    assert not at.exception, f"Erro ao navegar para '{page_name}': {at.exception}"


def test_dashboard_filters_update_cleanly():
    at = AppTest.from_file(str(APP_PATH), default_timeout=20)
    at.run()
    at.slider(key="filter_years").set_value((2020, 2026)).run()
    assert not at.exception
    at.radio(key="nav_page").set_value("Análise estatística").run()
    assert not at.exception
