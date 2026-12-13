"""Transformação de séries macroeconômicas (IPEADATA) e extração programática
das tabelas mensais de produção/saída da Zona Franca de Manaus (Eletros/Suframa PDF).

Nota metodológica:
- Dados ZFM/Eletros são estritamente de contexto nacional (produção e saída industrial
  da Zona Franca de Manaus, 2022-01 a 2026-06) e nunca devem ser atribuídos a Fortaleza.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
import numpy as np
import pandas as pd
from pypdf import PdfReader

from src.extraction.config import EXTERNAL_DIR, PROCESSED_DIR, RAW_DIR, START_YEAR

PT_MONTHS = {
    "jan": 1,
    "fev": 2,
    "mar": 3,
    "abr": 4,
    "mai": 5,
    "jun": 6,
    "jul": 7,
    "ago": 8,
    "set": 9,
    "out": 10,
    "nov": 11,
    "dez": 12,
}


def _parse_br_int(token: str) -> int:
    return int(token.replace(".", "").strip())


def transform_ipeadata_macro(raw_dir: Path | None = None, output_dir: Path | None = None) -> pd.DataFrame:
    """Padroniza câmbio comercial USD/BRL (BM12_ERV12) e Selic mensal (BM12_TJOVER12)."""
    src_dir = raw_dir or (EXTERNAL_DIR / "ipeadata_macro")
    out_dir = output_dir or PROCESSED_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    series_files = {
        "cambio_usd_brl": src_dir / "usd_brl_venda_media_BM12_ERV12.json",
        "selic_mensal_pct": src_dir / "selic_mensal_BM12_TJOVER12.json",
    }

    merged: pd.DataFrame | None = None
    for col_name, fpath in series_files.items():
        payload = json.loads(fpath.read_text(encoding="utf-8"))
        rows = []
        for item in payload.get("value", []):
            dt_str = str(item.get("VALDATA", ""))[:10]
            val = item.get("VALVALOR")
            if not dt_str:
                continue
            dt = pd.Timestamp(dt_str).to_period("M").to_timestamp()
            if dt.year >= START_YEAR:
                rows.append({"data": dt, col_name: float(val) if val is not None else np.nan})
        df_s = pd.DataFrame(rows).drop_duplicates(subset=["data"], keep="last").sort_values("data")
        merged = df_s if merged is None else merged.merge(df_s, on="data", how="outer")

    assert merged is not None
    merged = merged.sort_values("data").reset_index(drop=True)
    # Variação percentual mensal e em 12 meses do câmbio
    merged["cambio_mom_pct"] = merged["cambio_usd_brl"].pct_change() * 100.0
    merged["cambio_yoy_pct"] = merged["cambio_usd_brl"].pct_change(12) * 100.0
    # Taxa Selic anualizada equivalente (aproximação composta mensal -> anual)
    merged["selic_anualizada_pct"] = ((1.0 + merged["selic_mensal_pct"] / 100.0) ** 12 - 1.0) * 100.0

    merged.to_parquet(out_dir / "macro_mensal.parquet", index=False)
    merged.to_csv(out_dir / "macro_mensal.csv", index=False)
    return merged


def _parse_zfm_page(text: str, prefix: str) -> pd.DataFrame:
    """Extrai os blocos mensais 'Produção' e 'Saída ZFM' de uma página do PDF da Eletros."""
    rows: dict[pd.Timestamp, dict[str, int]] = {}
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    for ln in lines:
        low = ln.lower()
        first_tok = low.split()[0] if low.split() else ""
        if first_tok not in PT_MONTHS:
            continue
        m_num = PT_MONTHS[first_tok]
        # Cada linha mensal repete o nome do mês duas vezes (lado esquerdo=Produção, lado direito=Saída ZFM)
        parts = re.split(rf"\b{first_tok}\b", low)
        # parts[0] é vazio, parts[1] é Produção, parts[2] é Saída ZFM
        if len(parts) < 3:
            continue

        for side_idx, side_name in [(1, "producao"), (2, "saida")]:
            # Extrai apenas tokens inteiros (ignora percentuais com '%')
            tokens = [tok for tok in parts[side_idx].split() if "%" not in tok and re.fullmatch(r"\d{1,3}(?:\.\d{3})*", tok)]
            years = [2022, 2023, 2024, 2025, 2026] if m_num <= 6 else [2022, 2023, 2024, 2025]
            if len(tokens) != len(years):
                raise ValueError(
                    f"Esperados {len(years)} valores inteiros em {prefix}/{side_name} mês {m_num}, obtidos {tokens}"
                )
            for yr, tok in zip(years, tokens):
                dt = pd.Timestamp(year=yr, month=m_num, day=1)
                rows.setdefault(dt, {})[f"zfm_{prefix}_{side_name}"] = _parse_br_int(tok)

    df = pd.DataFrame.from_dict(rows, orient="index").sort_index().reset_index().rename(columns={"index": "data"})
    return df


def transform_eletros_zfm(raw_dir: Path | None = None, output_dir: Path | None = None) -> pd.DataFrame:
    """Extrai diretamente do PDF oficial Eletros/Suframa (1S/2026) a série mensal nacional
    de produção e saída física da ZFM para AC Split System (pág. 2) e AC Janela (pág. 6).
    """
    src_dir = raw_dir or (RAW_DIR / "eletros")
    out_dir = output_dir or PROCESSED_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    pdf_path = src_dir / "Relatorio-de-Producao-ZFM_Semestral_1oS_2026_site.pdf"
    reader = PdfReader(str(pdf_path))

    df_split = _parse_zfm_page(reader.pages[1].extract_text(), prefix="split")
    df_janela = _parse_zfm_page(reader.pages[5].extract_text(), prefix="janela")

    df = df_split.merge(df_janela, on="data", how="outer").sort_values("data").reset_index(drop=True)
    df["zfm_ac_total_producao"] = df["zfm_split_producao"] + df["zfm_janela_producao"]
    df["zfm_ac_total_saida"] = df["zfm_split_saida"] + df["zfm_janela_saida"]

    # Validação interna contra os totais oficiais impressos na página 2 (Split System) do PDF
    split_tot_2024 = int(df.loc[df["data"].dt.year == 2024, "zfm_split_producao"].sum())
    split_tot_2025 = int(df.loc[df["data"].dt.year == 2025, "zfm_split_producao"].sum())
    split_1s_2026 = int(df.loc[df["data"].dt.year == 2026, "zfm_split_producao"].sum())
    if (split_tot_2024, split_tot_2025, split_1s_2026) != (5911891, 6280224, 1957954):
        raise ValueError(
            f"Divergência nos totais ZFM Split extraídos do PDF: {(split_tot_2024, split_tot_2025, split_1s_2026)}"
        )

    df.to_parquet(out_dir / "eletros_zfm_mensal.parquet", index=False)
    df.to_csv(out_dir / "eletros_zfm_mensal.csv", index=False)
    return df


if __name__ == "__main__":
    df_m = transform_ipeadata_macro()
    df_z = transform_eletros_zfm()
    print(f"Macro tratado: {df_m.shape} ({df_m['data'].min().date()}..{df_m['data'].max().date()})")
    print(f"Eletros ZFM tratado: {df_z.shape} ({df_z['data'].min().date()}..{df_z['data'].max().date()})")
