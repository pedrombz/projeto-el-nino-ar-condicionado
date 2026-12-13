"""Testes unitários e de integração da camada ETL (Fase 2)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.extraction.config import PROCESSED_DIR
from src.transformation.ibge_etl import chain_monthly_index
from src.transformation.noaa_etl import classify_official_enso
from src.validation.quality_checks import run_quality_checks


def test_noaa_official_enso_rule_requires_five_consecutive_seasons():
    # 4 meses >= +0.5 NÃO caracterizam El Niño oficial; 5 meses <= -0.5 caracterizam La Niña
    s = pd.Series([0.2, 0.5, 0.6, 0.7, 0.5, 0.3, -0.5, -0.6, -0.8, -0.7, -0.5, -0.2])
    phases = classify_official_enso(s)
    assert phases[:6] == ["Neutro"] * 6
    assert phases[6:11] == ["La Niña"] * 5
    assert phases[11] == "Neutro"


def test_noaa_official_enso_el_nino_run():
    s = pd.Series([0.4, 0.5, 0.8, 1.1, 1.5, 1.2, 0.9, 0.3])
    phases = classify_official_enso(s)
    assert phases == ["Neutro", "El Niño", "El Niño", "El Niño", "El Niño", "El Niño", "El Niño", "Neutro"]


def test_chain_monthly_index_preserves_leading_nans_and_chains_exact_math():
    dates = pd.Series(pd.date_range("2019-11-01", periods=5, freq="MS"))
    mom = pd.Series([np.nan, np.nan, 2.0, 10.0, -5.0])
    idx = chain_monthly_index(mom, base_date=pd.Timestamp("2020-01-01"), dates=dates)
    assert np.isnan(idx.iloc[0])
    assert np.isnan(idx.iloc[1])
    assert pytest.approx(idx.iloc[2], rel=1e-6) == 100.0
    assert pytest.approx(idx.iloc[3], rel=1e-6) == 110.0
    assert pytest.approx(idx.iloc[4], rel=1e-6) == 104.5


def test_consolidated_dataset_quality_checks_all_pass():
    report = run_quality_checks()
    assert report["all_checks_passed"] is True
    assert report["shape"]["rows"] == 143


def test_consolidated_dataset_preserves_documented_gaps_and_zfm_totals():
    df = pd.read_parquet(PROCESSED_DIR / "base_mensal_consolidada.parquet")
    # Sem 2027 fabricado
    assert (df["ano"] <= 2026).all()
    assert df["data"].max() == pd.Timestamp("2026-11-01")
    # Lacuna real IPCA Ar-condicionado RM Fortaleza em 2015-2019 preservada como NaN
    assert df.loc[df["ano"] < 2020, "ipca_ar_rmf_mom"].isna().all()
    assert df.loc[df["ano"] >= 2020, "ipca_ar_rmf_mom"].notna().all()
    # Coluna preco_ar nominal preservada como NaN
    assert df["preco_ar"].isna().all()
    # Totais oficiais Eletros/Suframa ZFM AC Split conferem na unidade
    assert int(df.loc[df["ano"] == 2024, "zfm_split_producao"].sum()) == 5_911_891
    assert int(df.loc[df["ano"] == 2025, "zfm_split_producao"].sum()) == 6_280_224
    assert int(df.loc[df["ano"] == 2026, "zfm_split_producao"].sum()) == 1_957_954
