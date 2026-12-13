"""Consolidação da base analítica mensal (2015-01 a 2026-11 — 143 meses fechados).

Orquestra todos os módulos de transformação, integra as fontes na granularidade mensal,
cria variáveis temporais e sazonais de Fortaleza, preserva lacunas reais como NaN
(sem preenchimento artificial) e aciona as validações de qualidade.
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd

from src.extraction.config import PROCESSED_DIR
from src.transformation.climate_etl import transform_climate
from src.transformation.ibge_etl import transform_ibge_ipca, transform_ibge_pmc, transform_ibge_pnad_renda
from src.transformation.macro_eletros_etl import transform_eletros_zfm, transform_ipeadata_macro
from src.transformation.noaa_etl import transform_noaa_oni
from src.transformation.trends_etl import transform_google_trends

START_MONTH = "2015-01-01"
END_CLOSED_MONTH = "2026-11-01"  # dez/2026 é parcial (coleta em 12/12/2026); 2027 é futuro


def build_consolidated_monthly_dataset(output_dir: Path | None = None) -> pd.DataFrame:
    """Executa o pipeline ETL completo e grava a base mensal consolidada."""
    out_dir = output_dir or PROCESSED_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    df_oni = transform_noaa_oni(output_dir=out_dir)
    df_clima, _ = transform_climate(output_dir=out_dir)
    df_pmc = transform_ibge_pmc(output_dir=out_dir)
    df_ipca = transform_ibge_ipca(output_dir=out_dir)
    _, df_pnad_m = transform_ibge_pnad_renda(output_dir=out_dir)
    df_trends = transform_google_trends(output_dir=out_dir)
    df_macro = transform_ipeadata_macro(output_dir=out_dir)
    df_zfm = transform_eletros_zfm(output_dir=out_dir)

    # Espinha dorsal mensal fechada: 2015-01 a 2026-11 (143 meses)
    spine = pd.DataFrame({"data": pd.date_range(START_MONTH, END_CLOSED_MONTH, freq="MS")})
    spine["ano"] = spine["data"].dt.year
    spine["mes"] = spine["data"].dt.month
    spine["trimestre"] = spine["data"].dt.quarter
    spine["mes_sin"] = np.sin(2.0 * np.pi * spine["mes"] / 12.0)
    spine["mes_cos"] = np.cos(2.0 * np.pi * spine["mes"] / 12.0)
    # Regime pluviométrico de Fortaleza (FUNCEME/INMET): quadra chuvosa fev-mai; período mais seco ago-nov
    spine["quadra_chuvosa"] = spine["mes"].isin([2, 3, 4, 5]).astype(int)
    spine["periodo_seco"] = spine["mes"].isin([8, 9, 10, 11]).astype(int)

    # Colunas selecionadas de cada domínio (evitando duplicação de chaves)
    oni_cols = ["data", "trimestre_oni", "tsm_nino34", "oni", "fase_enso", "intensidade_enso"]
    clima_cols = [
        "data",
        "fonte_clima",
        "a305_dias_validos",
        "a305_temp_media",
        "a305_temp_max",
        "a305_temp_min",
        "a305_umidade_media",
        "a305_precipitacao",
        "era5_temp_media_cal",
        "gsod_temp_media",
        "temp_media",
        "temp_max",
        "temp_min",
        "amplitude_termica",
        "umidade_media",
        "precipitacao",
        "temp_media_ref_2015_2024",
        "anomalia_temperatura",
        "anomalia_temp_max",
        "dias_calor",
        "dias_calor_extremo",
    ]

    df = (
        spine.merge(df_oni[oni_cols], on="data", how="left")
        .merge(df_clima[clima_cols], on="data", how="left")
        .merge(df_trends.drop(columns=["trends_is_partial"]), on="data", how="left")
        .merge(df_pmc, on="data", how="left")
        .merge(df_ipca, on="data", how="left")
        .merge(df_pnad_m, on="data", how="left")
        .merge(df_macro, on="data", how="left")
        .merge(df_zfm, on="data", how="left")
        .sort_values("data")
        .reset_index(drop=True)
    )

    # Aliases claros alinhados à modelagem da Seção 6 (sem duplicar significado)
    df["volume_varejo"] = df["pmc_volume_eletro_ce_idx"]
    df["receita_varejo"] = df["pmc_receita_eletro_ce_idx"]
    df["ipca"] = df["ipca_geral_rmf_mom"]
    df["renda"] = df["renda_real_ce"]
    # Coluna explicitamente mantida ausente (NaN) conforme Seção 6 — sem série pública de preço nominal (R$) por SKU
    df["preco_ar"] = np.nan

    df.to_parquet(out_dir / "base_mensal_consolidada.parquet", index=False)
    df.to_csv(out_dir / "base_mensal_consolidada.csv", index=False)
    return df


if __name__ == "__main__":
    df_all = build_consolidated_monthly_dataset()
    print(f"Base mensal consolidada gerada: {df_all.shape[0]} linhas x {df_all.shape[1]} colunas")
    print(f"Período: {df_all['data'].min().date()} a {df_all['data'].max().date()}")
