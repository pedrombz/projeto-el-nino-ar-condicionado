"""Validações automatizadas de qualidade, consistência física, duplicidades,
valores ausentes e detecção de outliers na base mensal consolidada.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd

from src.extraction.config import PROCESSED_DIR, RESULTS_DIR


def detect_outliers_iqr(series: pd.Series, k: float = 1.5) -> dict:
    """Identifica outliers via critério IQR (sem removê-los automaticamente)."""
    s = pd.to_numeric(series, errors="coerce").dropna()
    if len(s) < 10:
        return {"n_valid": int(len(s)), "n_outliers": 0, "lower": None, "upper": None, "indices": []}
    q1, q3 = float(s.quantile(0.25)), float(s.quantile(0.75))
    iqr = q3 - q1
    lower = q1 - k * iqr
    upper = q3 + k * iqr
    mask = (s < lower) | (s > upper)
    return {
        "n_valid": int(len(s)),
        "n_outliers": int(mask.sum()),
        "q1": round(q1, 3),
        "q3": round(q3, 3),
        "lower": round(lower, 3),
        "upper": round(upper, 3),
        "outlier_positions": [int(i) for i in s[mask].index.tolist()],
    }


def run_quality_checks(data_path: Path | None = None) -> dict:
    """Executa bateria completa de verificações na base mensal consolidada."""
    src = data_path or (PROCESSED_DIR / "base_mensal_consolidada.parquet")
    df = pd.read_parquet(src)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    checks: list[dict] = []

    def add_check(name: str, passed: bool, details: str) -> None:
        checks.append({"check": name, "passed": bool(passed), "details": details})

    # 1. Continuidade temporal e ausência de 2027 fabricado
    expected_dates = pd.date_range("2015-01-01", "2026-11-01", freq="MS")
    add_check(
        "continuidade_mensal_2015_2026_11",
        len(df) == len(expected_dates) and (df["data"].values == expected_dates.values).all(),
        f"Esperados {len(expected_dates)} meses contínuos; encontrados {len(df)} ({df['data'].min().date()}..{df['data'].max().date()}).",
    )
    add_check(
        "sem_dados_2027_fabricados",
        int((df["ano"] >= 2027).sum()) == 0,
        f"Linhas com ano >= 2027: {int((df['ano'] >= 2027).sum())}.",
    )
    add_check(
        "sem_duplicidades_data",
        not df["data"].duplicated().any(),
        f"Datas duplicadas: {int(df['data'].duplicated().sum())}.",
    )

    # 2. Consistência física climática
    temp_order_ok = bool(
        ((df["temp_min"] <= df["temp_media"]) & (df["temp_media"] <= df["temp_max"])).all()
    )
    add_check(
        "ordem_fisica_temperaturas",
        temp_order_ok,
        "Verifica temp_min <= temp_media <= temp_max em todos os 143 meses.",
    )
    hum_ok = bool(df["umidade_media"].between(20.0, 100.0).all())
    add_check(
        "limites_fisicos_umidade",
        hum_ok,
        f"Intervalo observado de umidade: [{df['umidade_media'].min():.2f}%, {df['umidade_media'].max():.2f}%].",
    )
    prec_ok = bool((df["precipitacao"] >= 0.0).all())
    add_check(
        "precipitacao_nao_negativa",
        prec_ok,
        f"Mínimo={df['precipitacao'].min():.2f} mm, Máximo={df['precipitacao'].max():.2f} mm.",
    )
    hot_ok = bool(((df["dias_calor"] >= 0) & (df["dias_calor"] <= 31) & (df["dias_calor_extremo"] <= df["dias_calor"])).all())
    add_check(
        "consistencia_dias_calor",
        hot_ok,
        f"dias_calor em [{int(df['dias_calor'].min())}, {int(df['dias_calor'].max())}], sempre >= dias_calor_extremo.",
    )

    # 3. Consistência ENSO / ONI
    enso_valid_rows = df[df["fase_enso"].notna()]
    el_nino_ok = bool((enso_valid_rows.loc[enso_valid_rows["fase_enso"] == "El Niño", "oni"] >= 0.5).all())
    la_nina_ok = bool((enso_valid_rows.loc[enso_valid_rows["fase_enso"] == "La Niña", "oni"] <= -0.5).all())
    add_check(
        "consistencia_regra_noaa_enso",
        el_nino_ok and la_nina_ok,
        f"El Niño sempre ONI >= +0.5 ({el_nino_ok}); La Niña sempre ONI <= -0.5 ({la_nina_ok}).",
    )

    # 4. Consistência Google Trends (escala 0-100)
    gt_ok = bool(df["interesse_ar"].between(0, 100).all())
    add_check(
        "google_trends_escala_0_100",
        gt_ok,
        f"interesse_ar em [{df['interesse_ar'].min()}, {df['interesse_ar'].max()}].",
    )

    # 5. Preservação de lacunas reais (nunca preenchidas com zero indevidamente)
    ipca_ar_pre2020_nan = bool(df.loc[df["ano"] < 2020, "ipca_ar_rmf_mom"].isna().all())
    ipca_ar_2020plus_ok = bool(df.loc[df["ano"] >= 2020, "ipca_ar_rmf_mom"].notna().all())
    add_check(
        "preservacao_lacuna_ipca_ar_fortaleza_2015_2019",
        ipca_ar_pre2020_nan and ipca_ar_2020plus_ok,
        f"2015–2019 totalmente NaN={ipca_ar_pre2020_nan}; 2020–2026/11 totalmente preenchido={ipca_ar_2020plus_ok}.",
    )
    preco_ar_all_nan = bool(df["preco_ar"].isna().all())
    add_check(
        "preservacao_ausencia_preco_ar_nominal",
        preco_ar_all_nan,
        "Coluna preco_ar mantida integralmente NaN (sem preços nominais históricos inventados).",
    )

    # 6. Auditoria de valores ausentes nas variáveis-chave
    key_cols = [
        "oni",
        "fase_enso",
        "a305_temp_media",
        "temp_media",
        "temp_max",
        "temp_min",
        "umidade_media",
        "precipitacao",
        "anomalia_temperatura",
        "dias_calor",
        "interesse_ar",
        "volume_varejo",
        "receita_varejo",
        "ipca_geral_rmf_mom",
        "ipca_eletro_rmf_mom",
        "ipca_ar_rmf_mom",
        "ipca_ar_br_mom",
        "renda_real_ce",
        "renda_real_fortaleza",
        "cambio_usd_brl",
        "selic_mensal_pct",
        "zfm_split_producao",
        "preco_ar",
    ]
    missing_summary = {}
    for col in key_cols:
        n_miss = int(df[col].isna().sum())
        missing_summary[col] = {
            "n_valid": int(len(df) - n_miss),
            "n_missing": n_miss,
            "pct_missing": round(n_miss / len(df) * 100.0, 2),
        }

    # 7. Auditoria de outliers via IQR (apenas diagnóstico, sem remoção)
    outlier_cols = [
        "temp_media",
        "temp_max",
        "anomalia_temperatura",
        "precipitacao",
        "interesse_ar",
        "volume_varejo",
        "ipca_geral_rmf_mom",
        "ipca_ar_rmf_mom",
        "cambio_usd_brl",
    ]
    outliers = {}
    for col in outlier_cols:
        info = detect_outliers_iqr(df[col])
        dates_out = [df.loc[i, "data"].strftime("%Y-%m") for i in info.pop("outlier_positions", [])]
        info["outlier_months"] = dates_out
        outliers[col] = info

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_path": str(src.relative_to(PROCESSED_DIR.parent.parent)),
        "shape": {"rows": int(df.shape[0]), "columns": int(df.shape[1])},
        "all_checks_passed": all(c["passed"] for c in checks),
        "checks": checks,
        "missing_summary": missing_summary,
        "outliers_iqr": outliers,
    }

    (RESULTS_DIR / "phase2_quality_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return report


if __name__ == "__main__":
    rep = run_quality_checks()
    print("All checks passed:", rep["all_checks_passed"])
    for c in rep["checks"]:
        status = "PASS" if c["passed"] else "FAIL"
        print(f"  [{status}] {c['check']}: {c['details']}")
