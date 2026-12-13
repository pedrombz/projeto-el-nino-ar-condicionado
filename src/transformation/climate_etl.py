"""Transformação e calibração documentada dos dados meteorológicos de Fortaleza.

Fontes integradas:
1) Primária oficial: INMET Estação Automática A305 (horária, 2015–2025, com lacunas severas em 2024–2025 e ausência em 2026).
2) Complementar reanálise 1: Open-Meteo Archive / ECMWF ERA5 (diária, 2015-01-01 a 2026-11-30, 100% contínua).
3) Complementar reanálise 2: NASA POWER / MERRA-2 (diária, 2015-01-01 a 2026-11-30, 100% contínua).
4) Complementar superfície: NOAA NCEI GSOD Estação 823980 (Aeroporto Pinto Martins - SBFZ, 2015–2025-08).

Regras de qualidade e transparência:
- Nunca preenche valores ausentes com zero.
- Um dia da A305 só é aceito se possuir >= 18 horas válidas de temperatura.
- Um mês da A305 só é considerado completo/confiável se possuir >= 24 dias válidos.
- As colunas brutas da A305 (prefixo `a305_`) preservam `NaN` nos meses incompletos ou ausentes.
- As colunas contínuas (`temp_media`, `temp_max`, `temp_min`, `umidade_media`, `precipitacao`,
  `dias_calor`, `dias_calor_extremo`) utilizam A305 pura quando >= 24 dias válidos (99 meses)
  e reanálise calibrada sazonalmente (ERA5 para temperatura/umidade/dias_calor; NASA POWER
  multiplicativamente calibrada para precipitação) nos 44 meses de falha/ausência da A305,
  com flag explícita `fonte_clima`.
- A anomalia térmica é calculada em relação à climatologia mensal observada/calibrada
  do decênio de referência 2015–2024 (documentado em docs/methodology.md).
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd

from src.extraction.config import EXTERNAL_DIR, PROCESSED_DIR, RAW_DIR, RESULTS_DIR

MIN_VALID_HOURS_PER_DAY = 18
MIN_VALID_DAYS_PER_MONTH = 24
HOT_DAY_THRESHOLD_C = 32.0
EXTREME_HOT_DAY_THRESHOLD_C = 32.9  # ~p90 empírico da T_max diária em Fortaleza (A305)


def _load_inmet_a305_daily(inmet_dir: Path) -> pd.DataFrame:
    files = sorted(inmet_dir.glob("INMET_*.CSV"))
    if not files:
        raise FileNotFoundError(f"Nenhum CSV do INMET encontrado em {inmet_dir}")

    frames = []
    for f in files:
        df = pd.read_csv(
            f,
            sep=";",
            skiprows=8,
            encoding="latin1",
            decimal=",",
            na_values=["-9999", "-9999.0", "-9999,0", ""],
        )
        dt_col = df.columns[0]
        t_col = [c for c in df.columns if "BULBO SECO" in c.upper()][0]
        tmax_col = [c for c in df.columns if "TEMPERATURA MÁXIMA" in c.upper() or "TEMPERATURA MAXIMA" in c.upper()][0]
        tmin_col = [c for c in df.columns if "TEMPERATURA MÍNIMA" in c.upper() or "TEMPERATURA MINIMA" in c.upper()][0]
        h_col = [c for c in df.columns if "UMIDADE RELATIVA DO AR, HORARIA" in c.upper()][0]
        p_col = [c for c in df.columns if "PRECIPIT" in c.upper()][0]

        sub = pd.DataFrame(
            {
                "date": pd.to_datetime(df[dt_col], errors="coerce"),
                "temp": pd.to_numeric(df[t_col], errors="coerce"),
                "tmax": pd.to_numeric(df[tmax_col], errors="coerce"),
                "tmin": pd.to_numeric(df[tmin_col], errors="coerce"),
                "hum": pd.to_numeric(df[h_col], errors="coerce"),
                "prec": pd.to_numeric(df[p_col], errors="coerce"),
            }
        )
        # Filtros de sanidade física para Fortaleza (equatorial litorâneo)
        sub.loc[(sub["temp"] < 15.0) | (sub["temp"] > 45.0), "temp"] = np.nan
        sub.loc[(sub["tmax"] < 15.0) | (sub["tmax"] > 45.0), "tmax"] = np.nan
        sub.loc[(sub["tmin"] < 15.0) | (sub["tmin"] > 45.0), "tmin"] = np.nan
        sub.loc[(sub["hum"] < 5.0) | (sub["hum"] > 100.0), "hum"] = np.nan
        sub.loc[(sub["prec"] < 0.0) | (sub["prec"] > 300.0), "prec"] = np.nan
        frames.append(sub)

    hourly = pd.concat(frames, ignore_index=True).dropna(subset=["date"])

    daily = (
        hourly.groupby("date", as_index=False)
        .agg(
            a305_horas_validas=("temp", "count"),
            a305_horas_prec=("prec", "count"),
            a305_temp=("temp", "mean"),
            a305_tmax=("tmax", "max"),
            a305_tmin=("tmin", "min"),
            a305_hum=("hum", "mean"),
            a305_prec=("prec", "sum"),
        )
    )
    # Invalida dias com menos de 18 horas válidas (nunca preenche com zero)
    invalid_temp_day = daily["a305_horas_validas"] < MIN_VALID_HOURS_PER_DAY
    for col in ["a305_temp", "a305_tmax", "a305_tmin", "a305_hum"]:
        daily.loc[invalid_temp_day, col] = np.nan
    daily.loc[daily["a305_horas_prec"] < MIN_VALID_HOURS_PER_DAY, "a305_prec"] = np.nan
    return daily


def _load_era5_daily(comp_dir: Path) -> pd.DataFrame:
    payload = json.loads(
        (comp_dir / "open_meteo_era5_fortaleza_daily_2015_2026.json").read_text(encoding="utf-8")
    )["daily"]
    return pd.DataFrame(
        {
            "date": pd.to_datetime(payload["time"]),
            "era5_temp": pd.to_numeric(payload["temperature_2m_mean"], errors="coerce"),
            "era5_tmax": pd.to_numeric(payload["temperature_2m_max"], errors="coerce"),
            "era5_tmin": pd.to_numeric(payload["temperature_2m_min"], errors="coerce"),
            "era5_hum": pd.to_numeric(payload["relative_humidity_2m_mean"], errors="coerce"),
            "era5_prec": pd.to_numeric(payload["precipitation_sum"], errors="coerce"),
        }
    )


def _load_nasa_daily(comp_dir: Path) -> pd.DataFrame:
    param = json.loads(
        (comp_dir / "nasa_power_fortaleza_daily_2015_2026.json").read_text(encoding="utf-8")
    )["properties"]["parameter"]
    df = pd.DataFrame(
        {
            "date": pd.to_datetime(list(param["T2M"].keys()), format="%Y%m%d"),
            "nasa_temp": pd.to_numeric(list(param["T2M"].values()), errors="coerce"),
            "nasa_tmax": pd.to_numeric(list(param["T2M_MAX"].values()), errors="coerce"),
            "nasa_tmin": pd.to_numeric(list(param["T2M_MIN"].values()), errors="coerce"),
            "nasa_hum": pd.to_numeric(list(param["RH2M"].values()), errors="coerce"),
            "nasa_prec": pd.to_numeric(list(param["PRECTOTCORR"].values()), errors="coerce"),
        }
    )
    for col in ["nasa_temp", "nasa_tmax", "nasa_tmin", "nasa_hum", "nasa_prec"]:
        df.loc[df[col] <= -900, col] = np.nan
    return df


def _load_gsod_sbfz_daily(comp_dir: Path) -> pd.DataFrame:
    gsod_dir = comp_dir / "gsod_sbfz"
    files = sorted(gsod_dir.glob("gsod_823980_sbfz_*.csv"))
    if not files:
        return pd.DataFrame(columns=["date", "gsod_temp", "gsod_tmax", "gsod_tmin"])
    raw = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)

    def _f_to_c(series: pd.Series) -> pd.Series:
        s = pd.to_numeric(series, errors="coerce").replace(9999.9, np.nan)
        return (s - 32.0) * 5.0 / 9.0

    out = pd.DataFrame(
        {
            "date": pd.to_datetime(raw["DATE"], errors="coerce"),
            "gsod_temp": _f_to_c(raw["TEMP"]),
            "gsod_tmax": _f_to_c(raw["MAX"]),
            "gsod_tmin": _f_to_c(raw["MIN"]),
        }
    ).dropna(subset=["date"])
    return out.drop_duplicates(subset=["date"]).sort_values("date").reset_index(drop=True)


def transform_climate(
    inmet_dir: Path | None = None,
    comp_dir: Path | None = None,
    output_dir: Path | None = None,
) -> tuple[pd.DataFrame, dict]:
    """Executa ETL climático completo de Fortaleza (diário -> mensal) com calibração auditável."""
    inm_dir = inmet_dir or (RAW_DIR / "inmet")
    c_dir = comp_dir or (EXTERNAL_DIR / "clima_complementar")
    out_dir = output_dir or PROCESSED_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    d_a305 = _load_inmet_a305_daily(inm_dir)
    d_era5 = _load_era5_daily(c_dir)
    d_nasa = _load_nasa_daily(c_dir)
    d_gsod = _load_gsod_sbfz_daily(c_dir)

    # Base diária completa 2015-01-01 a 2026-11-30
    daily = (
        d_era5.merge(d_nasa, on="date", how="outer")
        .merge(d_a305, on="date", how="left")
        .merge(d_gsod, on="date", how="left")
        .sort_values("date")
        .reset_index(drop=True)
    )
    daily["mes"] = daily["date"].dt.month
    daily["data"] = daily["date"].dt.to_period("M").dt.to_timestamp()

    # Calibração sazonal aditiva (por mês do ano) de ERA5 contra dias válidos da A305
    overlap = daily[daily["a305_temp"].notna()].copy()
    calibration_params: dict[str, dict] = {"additive_bias_era5_by_month": {}}
    for var in ["temp", "tmax", "tmin", "hum"]:
        bias_m = (overlap[f"a305_{var}"] - overlap[f"era5_{var}"]).groupby(overlap["mes"]).mean()
        calibration_params["additive_bias_era5_by_month"][var] = {
            int(k): round(float(v), 4) for k, v in bias_m.items()
        }
        daily[f"era5_{var}_cal"] = daily[f"era5_{var}"] + daily["mes"].map(bias_m)
    daily["era5_hum_cal"] = daily["era5_hum_cal"].clip(0.0, 100.0)

    # Garantia física diária na série calibrada ERA5: tmin <= temp <= tmax
    daily["era5_tmax_cal"] = np.maximum(daily["era5_tmax_cal"], daily["era5_temp_cal"])
    daily["era5_tmin_cal"] = np.minimum(daily["era5_tmin_cal"], daily["era5_temp_cal"])

    # Calibração multiplicativa mensal de precipitação (NASA POWER -> A305)
    # Aplicada apenas nos meses de falha da A305; razão global calculada nos meses completos
    monthly_raw = daily.groupby("data", as_index=False).agg(
        mes=("mes", "first"),
        dias_no_mes=("date", "count"),
        a305_dias_validos=("a305_temp", "count"),
        a305_dias_prec=("a305_prec", "count"),
        a305_temp_media=("a305_temp", "mean"),
        a305_temp_max=("a305_tmax", "mean"),
        a305_temp_min=("a305_tmin", "mean"),
        a305_umidade_media=("a305_hum", "mean"),
        a305_precipitacao=("a305_prec", "sum"),
        a305_dias_calor=("a305_tmax", lambda s: int((s >= HOT_DAY_THRESHOLD_C).sum())),
        a305_dias_calor_extremo=("a305_tmax", lambda s: int((s >= EXTREME_HOT_DAY_THRESHOLD_C).sum())),
        era5_temp_media_cal=("era5_temp_cal", "mean"),
        era5_temp_max_cal=("era5_tmax_cal", "mean"),
        era5_temp_min_cal=("era5_tmin_cal", "mean"),
        era5_umidade_media_cal=("era5_hum_cal", "mean"),
        era5_precipitacao=("era5_prec", "sum"),
        era5_dias_calor_cal=("era5_tmax_cal", lambda s: int((s >= HOT_DAY_THRESHOLD_C).sum())),
        era5_dias_calor_extremo_cal=("era5_tmax_cal", lambda s: int((s >= EXTREME_HOT_DAY_THRESHOLD_C).sum())),
        nasa_temp_media=("nasa_temp", "mean"),
        nasa_umidade_media=("nasa_hum", "mean"),
        nasa_precipitacao=("nasa_prec", "sum"),
        gsod_dias_validos=("gsod_temp", "count"),
        gsod_temp_media=("gsod_temp", "mean"),
    )

    # Invalida agregados mensais da A305 quando < 24 dias válidos (nunca usa mês truncado)
    a305_ok = monthly_raw["a305_dias_validos"] >= MIN_VALID_DAYS_PER_MONTH
    a305_prec_ok = monthly_raw["a305_dias_prec"] >= MIN_VALID_DAYS_PER_MONTH

    for col in [
        "a305_temp_media",
        "a305_temp_max",
        "a305_temp_min",
        "a305_umidade_media",
        "a305_dias_calor",
        "a305_dias_calor_extremo",
    ]:
        monthly_raw.loc[~a305_ok, col] = np.nan
    monthly_raw.loc[~a305_prec_ok, "a305_precipitacao"] = np.nan

    # Fator de escala de precipitação NASA POWER -> A305 nos meses completos
    valid_prec_raw = monthly_raw[a305_prec_ok]
    nasa_prec_scale = float(valid_prec_raw["a305_precipitacao"].sum() / valid_prec_raw["nasa_precipitacao"].sum())
    calibration_params["nasa_precipitation_scale_factor"] = round(nasa_prec_scale, 4)
    monthly_raw["nasa_precipitacao_cal"] = (monthly_raw["nasa_precipitacao"] * nasa_prec_scale).clip(lower=0.0)
    valid_prec = monthly_raw[a305_prec_ok].copy()

    # Série climática consolidada contínua (A305 pura quando confiável; reanálise calibrada nas lacunas)
    monthly_raw["fonte_clima"] = np.where(a305_ok, "inmet_a305", "reanalise_calibrada_era5_nasa")
    monthly_raw["temp_media"] = np.where(a305_ok, monthly_raw["a305_temp_media"], monthly_raw["era5_temp_media_cal"])
    monthly_raw["temp_max"] = np.where(a305_ok, monthly_raw["a305_temp_max"], monthly_raw["era5_temp_max_cal"])
    monthly_raw["temp_min"] = np.where(a305_ok, monthly_raw["a305_temp_min"], monthly_raw["era5_temp_min_cal"])
    monthly_raw["umidade_media"] = np.where(a305_ok, monthly_raw["a305_umidade_media"], monthly_raw["era5_umidade_media_cal"])
    monthly_raw["precipitacao"] = np.where(a305_prec_ok, monthly_raw["a305_precipitacao"], monthly_raw["nasa_precipitacao_cal"])
    monthly_raw["dias_calor"] = np.where(a305_ok, monthly_raw["a305_dias_calor"], monthly_raw["era5_dias_calor_cal"])
    monthly_raw["dias_calor_extremo"] = np.where(
        a305_ok, monthly_raw["a305_dias_calor_extremo"], monthly_raw["era5_dias_calor_extremo_cal"]
    )
    monthly_raw["amplitude_termica"] = monthly_raw["temp_max"] - monthly_raw["temp_min"]

    # Anomalia térmica relativa à média climatológica mensal do decênio 2015–2024
    ref_mask = (monthly_raw["data"].dt.year >= 2015) & (monthly_raw["data"].dt.year <= 2024)
    clim_ref = monthly_raw.loc[ref_mask].groupby("mes")["temp_media"].mean()
    clim_ref_max = monthly_raw.loc[ref_mask].groupby("mes")["temp_max"].mean()
    monthly_raw["temp_media_ref_2015_2024"] = monthly_raw["mes"].map(clim_ref)
    monthly_raw["anomalia_temperatura"] = monthly_raw["temp_media"] - monthly_raw["temp_media_ref_2015_2024"]
    monthly_raw["anomalia_temp_max"] = monthly_raw["temp_max"] - monthly_raw["mes"].map(clim_ref_max)

    # Auditoria quantitativa da calibração nos meses completos da A305
    comp = monthly_raw[a305_ok].copy()
    comp_gsod = comp[comp["gsod_dias_validos"] >= MIN_VALID_DAYS_PER_MONTH]
    audit = {
        "total_months": int(len(monthly_raw)),
        "inmet_a305_complete_months": int(a305_ok.sum()),
        "reanalysis_calibrated_months": int((~a305_ok).sum()),
        "hot_day_threshold_c": HOT_DAY_THRESHOLD_C,
        "extreme_hot_day_threshold_c": EXTREME_HOT_DAY_THRESHOLD_C,
        "climatology_reference_period": "2015-2024",
        "calibration_parameters": calibration_params,
        "validation_on_complete_a305_months": {
            "n_months": int(len(comp)),
            "era5_cal_temp_media": {
                "pearson_r": round(float(comp["a305_temp_media"].corr(comp["era5_temp_media_cal"])), 4),
                "rmse_c": round(float(np.sqrt(((comp["a305_temp_media"] - comp["era5_temp_media_cal"]) ** 2).mean())), 4),
                "mae_c": round(float(np.abs(comp["a305_temp_media"] - comp["era5_temp_media_cal"]).mean()), 4),
            },
            "era5_cal_temp_max": {
                "pearson_r": round(float(comp["a305_temp_max"].corr(comp["era5_temp_max_cal"])), 4),
                "rmse_c": round(float(np.sqrt(((comp["a305_temp_max"] - comp["era5_temp_max_cal"]) ** 2).mean())), 4),
            },
            "era5_cal_temp_min": {
                "pearson_r": round(float(comp["a305_temp_min"].corr(comp["era5_temp_min_cal"])), 4),
                "rmse_c": round(float(np.sqrt(((comp["a305_temp_min"] - comp["era5_temp_min_cal"]) ** 2).mean())), 4),
            },
            "era5_cal_umidade": {
                "pearson_r": round(float(comp["a305_umidade_media"].corr(comp["era5_umidade_media_cal"])), 4),
                "rmse_pct": round(float(np.sqrt(((comp["a305_umidade_media"] - comp["era5_umidade_media_cal"]) ** 2).mean())), 4),
            },
            "nasa_cal_precipitacao": {
                "n_months": int(len(valid_prec)),
                "pearson_r": round(float(valid_prec["a305_precipitacao"].corr(valid_prec["nasa_precipitacao_cal"])), 4),
                "rmse_mm": round(
                    float(np.sqrt(((valid_prec["a305_precipitacao"] - valid_prec["nasa_precipitacao_cal"]) ** 2).mean())),
                    2,
                ),
            },
            "gsod_sbfz_surface_cross_check": {
                "n_months": int(len(comp_gsod)),
                "pearson_r": round(float(comp_gsod["a305_temp_media"].corr(comp_gsod["gsod_temp_media"])), 4),
                "bias_c": round(float((comp_gsod["gsod_temp_media"] - comp_gsod["a305_temp_media"]).mean()), 4),
                "rmse_c": round(float(np.sqrt(((comp_gsod["a305_temp_media"] - comp_gsod["gsod_temp_media"]) ** 2).mean())), 4),
            },
        },
    }

    # Salva diário, mensal e auditoria
    daily.to_parquet(out_dir / "clima_fortaleza_diario.parquet", index=False)
    monthly_raw.to_parquet(out_dir / "clima_fortaleza_mensal.parquet", index=False)
    monthly_raw.to_csv(out_dir / "clima_fortaleza_mensal.csv", index=False)
    (RESULTS_DIR / "climate_calibration_audit.json").write_text(
        json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return monthly_raw, audit


if __name__ == "__main__":
    df_c, aud = transform_climate()
    print(f"Clima tratado: {len(df_c)} meses ({df_c['data'].min().date()} a {df_c['data'].max().date()})")
    print(json.dumps(aud["validation_on_complete_a305_months"], indent=2, ensure_ascii=False))
