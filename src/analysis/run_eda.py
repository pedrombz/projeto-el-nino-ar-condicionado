"""Orquestrador da Fase 3 — Análise Exploratória de Dados (Clima, Demanda e Preços)."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from src.extraction.config import RESULTS_DIR
from src.analysis.eda_clima import run_eda_clima
from src.analysis.eda_demanda import run_eda_demanda
from src.analysis.eda_precos import run_eda_precos


def run_all_eda() -> dict:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "clima": run_eda_clima(),
        "demanda": run_eda_demanda(),
        "precos": run_eda_precos(),
    }
    out_file = RESULTS_DIR / "phase3_eda_summary.json"
    out_file.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


if __name__ == "__main__":
    res = run_all_eda()
    print(json.dumps(res, indent=2, ensure_ascii=False))
