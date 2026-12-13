"""Orquestrador da Fase 1 (Coleta e Diagnóstico de Fontes).

Executa todas as extrações reais de forma reproduzível e consolida
os metadados em reports/results/phase1_extraction_summary.json.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

from .config import RESULTS_DIR
from .google_trends import extract_google_trends
from .ibge_sidra import extract_ibge_ipca, extract_ibge_pmc, extract_ibge_pnad_renda
from .inmet import extract_complementary_climate, extract_inmet_a305
from .ipeadata_macro import extract_ipeadata_macro
from .ipece_eletros import extract_eletros_and_ipece, extract_noaa_gsod_sbfz
from .noaa_oni import extract_noaa_oni


def run_all_extractions() -> dict:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    summary = {
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "sources": {
            "noaa_oni": extract_noaa_oni(),
            "inmet_a305": extract_inmet_a305(),
            "clima_complementar_reanalise": extract_complementary_climate(),
            "noaa_gsod_sbfz": extract_noaa_gsod_sbfz(),
            "ibge_pmc": extract_ibge_pmc(),
            "ibge_ipca": extract_ibge_ipca(),
            "ibge_pnad_renda": extract_ibge_pnad_renda(),
            "ipeadata_macro": extract_ipeadata_macro(),
            "google_trends": extract_google_trends(),
            "eletros_ipece_relatorios": extract_eletros_and_ipece(),
        },
    }
    out_file = RESULTS_DIR / "phase1_extraction_summary.json"
    out_file.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


if __name__ == "__main__":
    res = run_all_extractions()
    print(f"Extração concluída. Resumo salvo em {RESULTS_DIR / 'phase1_extraction_summary.json'}")
