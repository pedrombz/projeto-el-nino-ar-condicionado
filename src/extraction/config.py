"""Configurações e caminhos compartilhados para a camada de extração."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
EXTERNAL_DIR = DATA_DIR / "external"
PROCESSED_DIR = DATA_DIR / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"
RESULTS_DIR = REPORTS_DIR / "results"

START_YEAR = 2015
END_YEAR = 2026

# Coordenadas da estação automática INMET A305 (Fortaleza - Campus do Pici / Itaperi)
# Serão verificadas diretamente nos cabeçalhos dos CSVs oficiais do INMET
FORTALEZA_LAT = -3.8158
FORTALEZA_LON = -38.5378

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    )
}
