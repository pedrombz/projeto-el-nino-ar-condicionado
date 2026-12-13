"""Transformação da série NOAA CPC Oceanic Niño Index (ONI)
com classificação oficial das fases ENSO.

Regra oficial da NOAA/CPC:
- Um episódio de El Niño exige pelo menos 5 médias trimestrais móveis sobrepostas
  consecutivas com anomalia ONI >= +0,5 °C.
- Um episódio de La Niña exige pelo menos 5 médias trimestrais móveis sobrepostas
  consecutivas com anomalia ONI <= -0,5 °C.
- Demais meses são classificados como Neutro.
A classificação é calculada sobre toda a série histórica (1950–2026) antes do
recorte 2015–2026 para evitar efeitos de borda em episódios iniciados em 2014.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

from src.extraction.config import PROCESSED_DIR, RAW_DIR, START_YEAR

SEASON_TO_CENTER_MONTH = {
    "DJF": 1,
    "JFM": 2,
    "FMA": 3,
    "MAM": 4,
    "AMJ": 5,
    "MJJ": 6,
    "JJA": 7,
    "JAS": 8,
    "ASO": 9,
    "SON": 10,
    "OND": 11,
    "NDJ": 12,
}


def classify_official_enso(oni_values: pd.Series, threshold: float = 0.5, min_run: int = 5) -> list[str]:
    """Aplica a regra oficial da NOAA de episódios consecutivos sobre a série ONI."""
    arr = pd.to_numeric(oni_values, errors="coerce").to_numpy()
    n = len(arr)
    labels = ["Neutro"] * n

    for sign, label in [(1, "El Niño"), (-1, "La Niña")]:
        cond = (arr * sign) >= threshold
        i = 0
        while i < n:
            if cond[i]:
                j = i
                while j < n and cond[j]:
                    j += 1
                if (j - i) >= min_run:
                    for k in range(i, j):
                        labels[k] = label
                i = j
            else:
                i += 1
    return labels


def classify_enso_intensity(oni: float, fase: str) -> str:
    """Classifica intensidade do episódio ENSO (referência operacional NOAA)."""
    if pd.isna(oni) or fase == "Neutro":
        return "Neutro"
    a = abs(float(oni))
    if a >= 2.0:
        return "Muito Forte"
    if a >= 1.5:
        return "Forte"
    if a >= 1.0:
        return "Moderado"
    return "Fraco"


def transform_noaa_oni(
    raw_file: Path | None = None,
    output_dir: Path | None = None,
    start_year: int = START_YEAR,
) -> pd.DataFrame:
    """Processa oni.ascii.txt e salva a tabela mensal tratada a partir de start_year."""
    src = raw_file or (RAW_DIR / "noaa" / "oni.ascii.txt")
    out_dir = output_dir or PROCESSED_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    lines = [ln.strip() for ln in src.read_text(encoding="utf-8").splitlines() if ln.strip()]
    rows = []
    for ln in lines[1:]:
        parts = ln.split()
        if len(parts) < 4:
            continue
        seas, yr, total_sst, anom = parts[0], int(parts[1]), float(parts[2]), float(parts[3])
        if seas not in SEASON_TO_CENTER_MONTH:
            raise ValueError(f"Trimestre ONI desconhecido: {seas}")
        month = SEASON_TO_CENTER_MONTH[seas]
        rows.append(
            {
                "data": pd.Timestamp(year=yr, month=month, day=1),
                "ano": yr,
                "mes": month,
                "trimestre_oni": seas,
                "tsm_nino34": total_sst,
                "oni": anom,
            }
        )

    df_full = pd.DataFrame(rows).sort_values("data").reset_index(drop=True)
    if df_full["data"].duplicated().any():
        raise ValueError("Datas duplicadas detectadas na série NOAA ONI.")

    # Classificação oficial sobre toda a série histórica (1950+)
    df_full["fase_enso"] = classify_official_enso(df_full["oni"])
    df_full["intensidade_enso"] = [
        classify_enso_intensity(o, f) for o, f in zip(df_full["oni"], df_full["fase_enso"])
    ]

    df = df_full[df_full["ano"] >= start_year].copy().reset_index(drop=True)
    df.to_parquet(out_dir / "noaa_oni_mensal.parquet", index=False)
    df.to_csv(out_dir / "noaa_oni_mensal.csv", index=False)
    return df


if __name__ == "__main__":
    res = transform_noaa_oni()
    print(f"NOAA ONI tratado: {len(res)} meses ({res['data'].min().date()} a {res['data'].max().date()})")
    print(res["fase_enso"].value_counts().to_dict())
