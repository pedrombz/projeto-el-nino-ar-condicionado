"""Extração de relatórios públicos oficiais da Eletros e do IPECE,
além da estação meteorológica de superfície NOAA GSOD (Aeroporto Pinto Martins - SBFZ).
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
import requests

from .config import DEFAULT_HEADERS, EXTERNAL_DIR, RAW_DIR

ELETROS_REPORTS = {
    "vendas_semestral_1s2026": (
        "https://eletros.org.br/wp-content/uploads/2026/08/"
        "Relatorio-de-Vendas-Eletros_Semestral_ate-1oSemestre-2026.pdf"
    ),
    "producao_zfm_1s2026": (
        "https://eletros.org.br/wp-content/uploads/2026/08/"
        "Relatorio-de-Producao-ZFM_Semestral_1oS_2026_site.pdf"
    ),
}

IPECE_REPORTS = {
    "pib_trimestral_2t2026": (
        "https://www.ipece.ce.gov.br/wp-content/uploads/sites/45/2026/09/"
        "APRESENTACAO_PIB_2o_TRIM_2026_IPECE.pdf"
    ),
    "ipece_conjuntura_2t2026": (
        "https://www.ipece.ce.gov.br/wp-content/uploads/sites/45/2026/10/"
        "IPECE_CONJUNTURA_2_trim2026.pdf"
    ),
    "enfoque_comercio_varejista_n307": (
        "https://www.ipece.ce.gov.br/wp-content/uploads/sites/45/2025/12/"
        "Enfoque_Economico_N307_011225.pdf"
    ),
}

NOAA_GSOD_TEMPLATE = (
    "https://www.ncei.noaa.gov/data/global-summary-of-the-day/access/{year}/82398099999.csv"
)


def _download_binary(url: str, dest: Path) -> dict:
    resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=60)
    resp.raise_for_status()
    dest.write_bytes(resp.content)
    return {
        "status": "downloaded",
        "url": url,
        "size_bytes": dest.stat().st_size,
        "local_file": str(dest.relative_to(RAW_DIR.parent.parent)),
    }


def extract_eletros_and_ipece() -> dict:
    """Baixa relatórios oficiais em PDF da Eletros e do IPECE para contextualização."""
    summary = {"downloaded_at_utc": datetime.now(timezone.utc).isoformat(), "eletros": {}, "ipece": {}}

    eletros_dir = RAW_DIR / "eletros"
    eletros_dir.mkdir(parents=True, exist_ok=True)
    for key, url in ELETROS_REPORTS.items():
        try:
            dest = eletros_dir / Path(url).name
            summary["eletros"][key] = _download_binary(url, dest)
        except Exception as exc:
            summary["eletros"][key] = {"status": "error", "url": url, "error": str(exc)}
    (eletros_dir / "metadata.json").write_text(
        json.dumps(summary["eletros"], indent=2, ensure_ascii=False), encoding="utf-8"
    )

    ipece_dir = RAW_DIR / "ipece"
    ipece_dir.mkdir(parents=True, exist_ok=True)
    for key, url in IPECE_REPORTS.items():
        try:
            dest = ipece_dir / Path(url).name
            summary["ipece"][key] = _download_binary(url, dest)
        except Exception as exc:
            summary["ipece"][key] = {"status": "error", "url": url, "error": str(exc)}
    (ipece_dir / "metadata.json").write_text(
        json.dumps(summary["ipece"], indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return summary


def extract_noaa_gsod_sbfz(start_year: int = 2015, end_year: int = 2026) -> dict:
    """Baixa dados diários da estação WMO 823980 (Aeroporto Pinto Martins - SBFZ, Fortaleza)
    do NOAA NCEI GSOD como segunda estação de superfície para validação cruzada com INMET A305.
    """
    out_dir = EXTERNAL_DIR / "clima_complementar" / "gsod_sbfz"
    out_dir.mkdir(parents=True, exist_ok=True)

    years = []
    for yr in range(start_year, end_year + 1):
        url = NOAA_GSOD_TEMPLATE.format(year=yr)
        try:
            resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=30)
            if resp.status_code == 404:
                years.append({"year": yr, "status": "unavailable_404", "url": url})
                continue
            resp.raise_for_status()
            dest = out_dir / f"gsod_823980_sbfz_{yr}.csv"
            dest.write_bytes(resp.content)
            rows = max(0, len(resp.text.splitlines()) - 1)
            years.append(
                {
                    "year": yr,
                    "status": "downloaded",
                    "rows": rows,
                    "url": url,
                    "local_file": str(dest.relative_to(EXTERNAL_DIR.parent.parent)),
                }
            )
        except Exception as exc:
            years.append({"year": yr, "status": "error", "url": url, "error": str(exc)})

    meta = {
        "source": "NOAA NCEI Global Summary of the Day (GSOD)",
        "station": "823980-99999 - FORTALEZA / PINTO MARTINS INTL (SBFZ)",
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "years": years,
    }
    (out_dir / "metadata.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return meta


if __name__ == "__main__":
    print("=== Eletros & IPECE ===")
    print(json.dumps(extract_eletros_and_ipece(), indent=2, ensure_ascii=False))
    print("\n=== NOAA GSOD SBFZ ===")
    print(json.dumps(extract_noaa_gsod_sbfz(), indent=2, ensure_ascii=False))
