"""Transformação das séries mensais do Google Trends (Ceará BR-CE e Brasil BR).

Regras:
- Mantém os índices relativos (0–100) sem atribuir significado de vendas efetivas.
- Preserva a flag `is_partial` (dezembro/2026 incompleto na data da coleta).
- Consolida séries individuais e painéis comparativos (BTUs e tecnologia na mesma escala).
"""

from __future__ import annotations

from pathlib import Path
import pandas as pd

from src.extraction.config import PROCESSED_DIR, RAW_DIR

INDIVIDUAL_MAP = {
    "trends_ar_condicionado_br_ce.csv": "interesse_ar_ce",
    "trends_ar_condicionado_br.csv": "interesse_ar_br",
    "trends_comprar_ar_condicionado_br_ce.csv": "interesse_comprar_ce",
    "trends_ar_condicionado_inverter_br_ce.csv": "interesse_inverter_ce",
    "trends_ar_condicionado_convencional_br_ce.csv": "interesse_convencional_ce",
    "trends_ar_condicionado_9000_btus_br_ce.csv": "interesse_9000_ce",
    "trends_ar_condicionado_12000_btus_br_ce.csv": "interesse_12000_ce",
    "trends_ar_condicionado_18000_btus_br_ce.csv": "interesse_18000_ce",
    "trends_instalacao_ar_condicionado_br_ce.csv": "interesse_instalacao_ce",
}


def transform_google_trends(raw_dir: Path | None = None, output_dir: Path | None = None) -> pd.DataFrame:
    """Consolida todos os CSVs do Google Trends em uma tabela mensal padronizada."""
    src_dir = raw_dir or (RAW_DIR / "google_trends")
    out_dir = output_dir or PROCESSED_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    merged: pd.DataFrame | None = None

    for fname, target_col in INDIVIDUAL_MAP.items():
        fpath = src_dir / fname
        df = pd.read_csv(fpath)
        val_col = [c for c in df.columns if c not in ("data", "is_partial")][0]
        sub = pd.DataFrame(
            {
                "data": pd.to_datetime(df["data"]),
                "trends_is_partial": df["is_partial"].astype(bool),
                target_col: pd.to_numeric(df[val_col], errors="coerce"),
            }
        )
        if merged is None:
            merged = sub
        else:
            merged = merged.merge(sub[["data", target_col]], on="data", how="outer")

    # Painel comparativo BTUs (mesma escala 0–100)
    f_btu = src_dir / "trends_comparativo_btus_br_ce.csv"
    if f_btu.exists():
        df_b = pd.read_csv(f_btu)
        sub_b = pd.DataFrame(
            {
                "data": pd.to_datetime(df_b["data"]),
                "comp_btu_9000_ce": pd.to_numeric(df_b["ar condicionado 9000"], errors="coerce"),
                "comp_btu_12000_ce": pd.to_numeric(df_b["ar condicionado 12000"], errors="coerce"),
                "comp_btu_18000_ce": pd.to_numeric(df_b["ar condicionado 18000"], errors="coerce"),
            }
        )
        merged = merged.merge(sub_b, on="data", how="left")

    # Painel comparativo Tecnologia (mesma escala 0–100)
    f_tec = src_dir / "trends_comparativo_tecnologia_br_ce.csv"
    if f_tec.exists():
        df_t = pd.read_csv(f_tec)
        sub_t = pd.DataFrame(
            {
                "data": pd.to_datetime(df_t["data"]),
                "comp_tec_inverter_ce": pd.to_numeric(df_t["ar condicionado inverter"], errors="coerce"),
                "comp_tec_convencional_ce": pd.to_numeric(df_t["ar condicionado convencional"], errors="coerce"),
            }
        )
        merged = merged.merge(sub_t, on="data", how="left")

    assert merged is not None
    merged = merged.sort_values("data").reset_index(drop=True)
    # Alias compatível com o esquema sugerido da base analítica
    merged["interesse_ar"] = merged["interesse_ar_ce"]

    merged.to_parquet(out_dir / "google_trends_mensal.parquet", index=False)
    merged.to_csv(out_dir / "google_trends_mensal.csv", index=False)
    return merged


if __name__ == "__main__":
    df_tr = transform_google_trends()
    print(f"Google Trends tratado: {df_tr.shape} ({df_tr['data'].min().date()}..{df_tr['data'].max().date()})")
    print("Parciais:", int(df_tr["trends_is_partial"].sum()))
