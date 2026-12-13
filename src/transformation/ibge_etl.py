"""Transformação das séries oficiais do IBGE (SIDRA):
1) PMC (Tabelas 8883 e 8880) — Volume de vendas e Receita nominal (CE e BR)
2) IPCA (Tabelas 1419 e 7060) — Variação mensal, acumulada 12m, peso e índices encadeados (RM Fortaleza e BR)
3) PNAD Contínua Trimestral (Tabela 5439) — Rendimento médio mensal real habitual (Fortaleza, RM Fortaleza, CE e BR)
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd

from src.extraction.config import PROCESSED_DIR, RAW_DIR


def _to_float(val) -> float:
    if val in (None, "-", "...", "", "X"):
        return np.nan
    return float(str(val).replace(",", "."))


def chain_monthly_index(mom_pct: pd.Series, base_date: pd.Timestamp, dates: pd.Series) -> pd.Series:
    """Constrói número-índice encadeado (base_date = 100) a partir de variações mensais (%).
    Retorna NaN para datas anteriores ao primeiro valor válido sem inventar histórico.
    """
    s = pd.Series(mom_pct.to_numpy(dtype=float), index=dates)
    idx = pd.Series(np.nan, index=dates, dtype=float)
    valid = s.dropna()
    if valid.empty:
        return idx

    # Calcula índice cumulativo arbitrário nos pontos válidos contínuos
    factors = 1.0 + (valid / 100.0)
    cum = factors.cumprod()

    if base_date in cum.index:
        base_val = cum.loc[base_date]
    else:
        base_val = cum.iloc[0]

    idx.loc[cum.index] = (cum / base_val) * 100.0
    return idx


def transform_ibge_pmc(raw_dir: Path | None = None, output_dir: Path | None = None) -> pd.DataFrame:
    """Transforma PMC Tabelas 8883 (atividades) e 8880 (varejo total) para formato mensal largo."""
    src_dir = raw_dir or (RAW_DIR / "ibge_pmc")
    out_dir = output_dir or PROCESSED_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    f8883 = sorted(src_dir.glob("pmc_8883_*.json"))[-1]
    f8880 = sorted(src_dir.glob("pmc_8880_*.json"))[-1]
    d8883 = json.loads(f8883.read_text(encoding="utf-8"))
    d8880 = json.loads(f8880.read_text(encoding="utf-8"))

    var_map = {
        "7169": "idx",
        "7170": "idx_sa",
        "11709": "yoy_pct",
        "11711": "acum12m_pct",
    }
    tipo_map = {
        "56735": "receita",
        "56736": "volume",
    }
    ativ_map = {
        "2759": "mov_eletro",
        "31556": "eletro",
    }
    loc_map = {
        "1": "br",
        "23": "ce",
    }

    records: dict[str, dict[str, float]] = {}

    for var_block in d8883:
        v_slug = var_map.get(str(var_block["id"]))
        if not v_slug:
            continue
        for res in var_block["resultados"]:
            c_dict = {str(c["id"]): next(iter(c["categoria"].keys())) for c in res["classificacoes"]}
            t_slug = tipo_map.get(c_dict.get("11046", ""))
            a_slug = ativ_map.get(c_dict.get("85", ""))
            if not t_slug or not a_slug:
                continue
            for serie in res["series"]:
                l_slug = loc_map.get(str(serie["localidade"]["id"]))
                if not l_slug:
                    continue
                col_name = f"pmc_{t_slug}_{a_slug}_{l_slug}_{v_slug}"
                for ym, val in serie["serie"].items():
                    records.setdefault(ym, {})[col_name] = _to_float(val)

    for var_block in d8880:
        v_slug = var_map.get(str(var_block["id"]))
        if not v_slug:
            continue
        for res in var_block["resultados"]:
            c_dict = {str(c["id"]): next(iter(c["categoria"].keys())) for c in res["classificacoes"]}
            t_slug = tipo_map.get(c_dict.get("11046", ""))
            if not t_slug:
                continue
            for serie in res["series"]:
                l_slug = loc_map.get(str(serie["localidade"]["id"]))
                if not l_slug:
                    continue
                col_name = f"pmc_{t_slug}_varejo_total_{l_slug}_{v_slug}"
                for ym, val in serie["serie"].items():
                    records.setdefault(ym, {})[col_name] = _to_float(val)

    df = pd.DataFrame.from_dict(records, orient="index")
    df.index = pd.to_datetime(df.index, format="%Y%m")
    df = df.sort_index().reset_index().rename(columns={"index": "data"})

    df.to_parquet(out_dir / "ibge_pmc_mensal.parquet", index=False)
    df.to_csv(out_dir / "ibge_pmc_mensal.csv", index=False)
    return df


def transform_ibge_ipca(raw_dir: Path | None = None, output_dir: Path | None = None) -> pd.DataFrame:
    """Concatena IPCA 1419 (2015–2019) e 7060 (2020–2026) sem preencher ausências com zero,
    construindo índices de preços encadeados (base 2020-01=100 e base 2015-01=100).
    """
    src_dir = raw_dir or (RAW_DIR / "ibge_ipca")
    out_dir = output_dir or PROCESSED_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    f1419 = sorted(src_dir.glob("ipca_1419_*.json"))[-1]
    f7060 = sorted(src_dir.glob("ipca_7060_*.json"))[-1]

    var_map = {
        "63": "mom",
        "69": "ytd",
        "2265": "acum12m",
        "66": "peso",
    }
    cat_map = {
        "7169": "geral",
        "7486": "artigos_resid",
        "7522": "eletro",
        "12434": "ar",
        "7530": "ventilador",
    }
    loc_map = {
        "1": "br",
        "2301": "rmf",
    }

    records: dict[str, dict[str, float]] = {}
    for fpath in [f1419, f7060]:
        payload = json.loads(fpath.read_text(encoding="utf-8"))
        for var_block in payload:
            v_slug = var_map.get(str(var_block["id"]))
            if not v_slug:
                continue
            for res in var_block["resultados"]:
                cat_id = next(iter(res["classificacoes"][0]["categoria"].keys()))
                c_slug = cat_map.get(str(cat_id))
                if not c_slug:
                    continue
                for serie in res["series"]:
                    l_slug = loc_map.get(str(serie["localidade"]["id"]))
                    if not l_slug:
                        continue
                    col_name = f"ipca_{c_slug}_{l_slug}_{v_slug}"
                    for ym, val in serie["serie"].items():
                        records.setdefault(ym, {})[col_name] = _to_float(val)

    df = pd.DataFrame.from_dict(records, orient="index")
    df.index = pd.to_datetime(df.index, format="%Y%m")
    df = df.sort_index().reset_index().rename(columns={"index": "data"})

    # Constrói números-índice encadeados (base 2020-01=100 para comparação direta com Ar-condicionado RMF,
    # e base 2015-01=100 para séries completas desde 2015)
    base_2020 = pd.Timestamp("2020-01-01")
    base_2015 = pd.Timestamp("2015-01-01")

    for loc in ["rmf", "br"]:
        for cat in ["geral", "artigos_resid", "eletro", "ar", "ventilador"]:
            mom_col = f"ipca_{cat}_{loc}_mom"
            if mom_col in df.columns:
                df[f"ipca_{cat}_{loc}_idx2020"] = chain_monthly_index(df[mom_col], base_2020, df["data"]).to_numpy()
                if not (loc == "rmf" and cat == "ar"):
                    df[f"ipca_{cat}_{loc}_idx2015"] = chain_monthly_index(df[mom_col], base_2015, df["data"]).to_numpy()

    # Preço real relativo do Ar-condicionado frente ao IPCA Geral (base 2020-01 = 100)
    df["ipca_ar_rmf_real_rel_geral_idx2020"] = (
        df["ipca_ar_rmf_idx2020"] / df["ipca_geral_rmf_idx2020"]
    ) * 100.0
    df["ipca_ar_br_real_rel_geral_idx2015"] = (
        df["ipca_ar_br_idx2015"] / df["ipca_geral_br_idx2015"]
    ) * 100.0

    df.to_parquet(out_dir / "ibge_ipca_mensal.parquet", index=False)
    df.to_csv(out_dir / "ibge_ipca_mensal.csv", index=False)
    return df


def transform_ibge_pnad_renda(raw_dir: Path | None = None, output_dir: Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Transforma PNAD Contínua 5439 (trimestral) e gera mapeamento mensal com flag de repetição trimestral.
    Preserva NaN na lacuna oficial da pandemia em Fortaleza/RM Fortaleza (2020T2–2022T1).
    """
    src_dir = raw_dir or (RAW_DIR / "ibge_pnad")
    out_dir = output_dir or PROCESSED_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    f5439 = sorted(src_dir.glob("pnad_5439_*.json"))[-1]
    payload = json.loads(f5439.read_text(encoding="utf-8"))

    loc_map = {
        ("N1", "1"): "renda_real_br",
        ("N3", "23"): "renda_real_ce",
        ("N7", "2301"): "renda_real_rmf",
        ("N6", "2304400"): "renda_real_fortaleza",
    }

    q_records: dict[str, dict[str, float]] = {}
    for serie in payload[0]["resultados"][0]["series"]:
        key = (str(serie["localidade"]["nivel"]["id"]), str(serie["localidade"]["id"]))
        col = loc_map.get(key)
        if not col:
            continue
        for yq, val in serie["serie"].items():
            q_records.setdefault(yq, {})[col] = _to_float(val)

    df_q = pd.DataFrame.from_dict(q_records, orient="index").sort_index().reset_index().rename(columns={"index": "trimestre_id"})
    df_q["ano"] = df_q["trimestre_id"].str[:4].astype(int)
    df_q["trimestre"] = df_q["trimestre_id"].str[4:].astype(int)
    df_q.to_parquet(out_dir / "ibge_pnad_renda_trimestral.parquet", index=False)
    df_q.to_csv(out_dir / "ibge_pnad_renda_trimestral.csv", index=False)

    # Expande cada trimestre para seus 3 meses correspondentes (sem interpolação artificial)
    m_rows = []
    for _, row in df_q.iterrows():
        q = int(row["trimestre"])
        y = int(row["ano"])
        for m in [(q - 1) * 3 + 1, (q - 1) * 3 + 2, (q - 1) * 3 + 3]:
            m_rows.append(
                {
                    "data": pd.Timestamp(year=y, month=m, day=1),
                    "renda_real_br": row["renda_real_br"],
                    "renda_real_ce": row["renda_real_ce"],
                    "renda_real_rmf": row["renda_real_rmf"],
                    "renda_real_fortaleza": row["renda_real_fortaleza"],
                    "renda_freq_origem": "trimestral_repetido_pnad5439",
                }
            )
    df_m = pd.DataFrame(m_rows).sort_values("data").reset_index(drop=True)
    return df_q, df_m


if __name__ == "__main__":
    pmc = transform_ibge_pmc()
    ipca = transform_ibge_ipca()
    pnad_q, pnad_m = transform_ibge_pnad_renda()
    print(f"PMC: {pmc.shape} ({pmc['data'].min().date()}..{pmc['data'].max().date()})")
    print(f"IPCA: {ipca.shape} ({ipca['data'].min().date()}..{ipca['data'].max().date()})")
    print(f"PNAD trimestral: {pnad_q.shape}, mensalizado: {pnad_m.shape}")
