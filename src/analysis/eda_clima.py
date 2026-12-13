"""Análise Exploratória Climática de Fortaleza e Episódios ENSO (Fase 3).

Responde às Perguntas 1, 2 e 3:
1. Como as temperaturas de Fortaleza evoluíram entre 2015 e 2026?
2. Quais foram os períodos de maior anomalia térmica?
3. Os episódios de El Niño coincidiram com temperaturas acima da média em Fortaleza?
"""

from __future__ import annotations

import json
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.extraction.config import PROCESSED_DIR, REPORTS_DIR, RESULTS_DIR
from src.analysis.plot_style import (
    ENSO_COLORS,
    MESES_PT,
    PALETTE,
    add_source_footer,
    apply_style,
    format_date_axis,
    shade_enso_episodes,
)

FIGURES_DIR = REPORTS_DIR / "figures"


def run_eda_clima(data_path: Path | None = None) -> dict:
    apply_style()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(data_path or (PROCESSED_DIR / "base_mensal_consolidada.parquet"))
    df = df.sort_values("data").reset_index(drop=True)

    # --- Estatísticas reais ---
    anual = (
        df.groupby("ano", as_index=False)
        .agg(
            meses=("mes", "count"),
            temp_media=("temp_media", "mean"),
            temp_max=("temp_max", "mean"),
            temp_min=("temp_min", "mean"),
            anomalia_media=("anomalia_temperatura", "mean"),
            dias_calor_total=("dias_calor", "sum"),
            dias_calor_extremo_total=("dias_calor_extremo", "sum"),
            precipitacao_total=("precipitacao", "sum"),
            umidade_media=("umidade_media", "mean"),
        )
        .round(3)
    )
    anual.to_csv(RESULTS_DIR / "eda_clima_anual.csv", index=False)

    sazonal = (
        df.groupby("mes", as_index=False)
        .agg(
            temp_media=("temp_media", "mean"),
            temp_max=("temp_max", "mean"),
            temp_min=("temp_min", "mean"),
            umidade_media=("umidade_media", "mean"),
            precipitacao_media=("precipitacao", "mean"),
            dias_calor_medio=("dias_calor", "mean"),
            dias_calor_extremo_medio=("dias_calor_extremo", "mean"),
        )
        .round(3)
    )
    sazonal.to_csv(RESULTS_DIR / "eda_clima_sazonal.csv", index=False)

    por_enso = (
        df.dropna(subset=["fase_enso"])
        .groupby("fase_enso", as_index=False)
        .agg(
            n_meses=("data", "count"),
            temp_media=("temp_media", "mean"),
            temp_max=("temp_max", "mean"),
            anomalia_media=("anomalia_temperatura", "mean"),
            anomalia_mediana=("anomalia_temperatura", "median"),
            anomalia_dp=("anomalia_temperatura", "std"),
            dias_calor_medio=("dias_calor", "mean"),
            precipitacao_media=("precipitacao", "mean"),
            umidade_media=("umidade_media", "mean"),
        )
        .round(3)
    )
    por_enso.to_csv(RESULTS_DIR / "eda_clima_por_enso.csv", index=False)

    top_anomalias = (
        df.nlargest(10, "anomalia_temperatura")[
            ["data", "temp_media", "temp_max", "anomalia_temperatura", "dias_calor", "oni", "fase_enso", "fonte_clima"]
        ]
        .assign(data=lambda x: x["data"].dt.strftime("%Y-%m"))
        .round(3)
    )
    top_anomalias.to_csv(RESULTS_DIR / "eda_clima_top_anomalias.csv", index=False)

    # Tendência linear simples anual de temperatura (2015–2026)
    t_idx = np.arange(len(df), dtype=float)
    slope_month, _ = np.polyfit(t_idx, df["anomalia_temperatura"].to_numpy(), 1)
    slope_decade_c = float(slope_month * 120.0)

    # --- FIGURA 01: Evolução da temperatura e anomalias com faixas ENSO ---
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 7.6), sharex=True, gridspec_kw={"height_ratios": [1.15, 1.0]})

    shade_enso_episodes(ax1, df)
    ax1.plot(df["data"], df["temp_max"], color=PALETTE["accent"], lw=1.6, alpha=0.85, label="Temperatura máxima média (°C)")
    ax1.plot(df["data"], df["temp_media"], color=PALETTE["primary"], lw=2.0, label="Temperatura média mensal (°C)")
    ax1.plot(
        df["data"],
        df["temp_media"].rolling(12, center=True).mean(),
        color="#000000",
        lw=2.0,
        ls="--",
        label="Média móvel 12 meses (°C)",
    )
    # Marca transição da perda da A305 a partir de mai/2024
    ax1.axvline(pd.Timestamp("2024-05-01"), color="#444444", ls=":", lw=1.2)
    ax1.text(
        pd.Timestamp("2024-05-15"),
        ax1.get_ylim()[0] + 0.3,
        "A305 inoperante\n(ERA5 calibrado)",
        fontsize=8,
        color="#444444",
    )
    ax1.set_title("Fortaleza (2015–2026): Evolução da Temperatura Mensal sob Episódios ENSO", loc="left")
    ax1.set_ylabel("Temperatura (°C)")
    ax1.legend(loc="upper left", ncol=3, fontsize=8.3)

    shade_enso_episodes(ax2, df)
    bar_colors = [PALETTE["el_nino"] if v >= 0 else PALETTE["la_nina"] for v in df["anomalia_temperatura"]]
    ax2.bar(df["data"], df["anomalia_temperatura"], width=24, color=bar_colors, alpha=0.85, label="Anomalia térmica mensal (°C)")
    ax2.axhline(0, color="#222222", lw=0.9)
    # Destaca os 3 maiores picos de anomalia
    for _, row in df.nlargest(3, "anomalia_temperatura").iterrows():
        ax2.annotate(
            f"{row['data'].strftime('%b/%y')}\n+{row['anomalia_temperatura']:.2f}°C",
            xy=(row["data"], row["anomalia_temperatura"]),
            xytext=(0, 8),
            textcoords="offset points",
            ha="center",
            fontsize=8,
            fontweight="bold",
            color="#8B0000",
        )
    ax2.set_ylim(df["anomalia_temperatura"].min() - 0.15, df["anomalia_temperatura"].max() + 0.35)
    ax2.set_title("Anomalia Térmica Mensal (Desvio frente à Referência Mensal 2015–2024)", loc="left")
    ax2.set_ylabel("Anomalia (°C)")
    format_date_axis(ax2, 1)

    add_source_footer(
        fig,
        "Fonte: INMET (Estação A305, 99 meses completos), ECMWF ERA5 calibrado sazonalmente (44 meses de lacuna, r=0,964) e NOAA CPC (ONI até out/2026).",
    )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "01_clima_evolucao_temperatura_enso.png")
    plt.close(fig)

    # --- FIGURA 02: Sazonalidade mensal (Temperatura, Dias de Calor e Precipitação) ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.8))

    x = np.arange(1, 13)
    ax1.bar(x, sazonal["precipitacao_media"], color=PALETTE["la_nina"], alpha=0.35, label="Precipitação média (mm)")
    ax1.set_ylabel("Precipitação média mensal (mm)", color=PALETTE["la_nina"])
    ax1.set_xticks(x)
    ax1.set_xticklabels(MESES_PT)
    ax1.set_title("Regime Pluviométrico vs Temperatura Média", loc="left")

    ax1_r = ax1.twinx()
    ax1_r.grid(False)
    ax1_r.spines["top"].set_visible(False)
    ax1_r.plot(x, sazonal["temp_media"], color=PALETTE["el_nino"], marker="o", lw=2.2, label="Temp. média (°C)")
    ax1_r.plot(x, sazonal["temp_max"], color=PALETTE["accent"], marker="s", lw=1.8, ls="--", label="Temp. máxima (°C)")
    ax1_r.set_ylabel("Temperatura (°C)", color=PALETTE["el_nino"])
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax1_r.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right", fontsize=8.3)

    ax2.bar(x - 0.18, sazonal["dias_calor_medio"], width=0.36, color=PALETTE["accent"], label="Dias com T_máx ≥ 32,0 °C")
    ax2.bar(x + 0.18, sazonal["dias_calor_extremo_medio"], width=0.36, color=PALETTE["el_nino"], label="Dias extremos (T_máx ≥ 32,9 °C, p90)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(MESES_PT)
    ax2.set_ylabel("Média de dias no mês")
    ax2.set_title("Sazonalidade de Dias Quentes em Fortaleza (2015–2026)", loc="left")
    ax2.legend(loc="upper left", fontsize=8.5)

    add_source_footer(
        fig,
        "Fonte: Base mensal consolidada (INMET A305 + ERA5/NASA POWER calibrados; 2015-01 a 2026-11). Quadra chuvosa: fev–mai; pico térmico: out–dez.",
    )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "02_clima_sazonalidade_precipitacao_calor.png")
    plt.close(fig)

    # --- FIGURA 03: Distribuição das anomalias por fase ENSO e relação Temperatura × Umidade ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.9))
    order = ["La Niña", "Neutro", "El Niño"]
    df_enso = df.dropna(subset=["fase_enso"]).copy()

    sns.boxplot(
        data=df_enso,
        x="fase_enso",
        y="anomalia_temperatura",
        hue="fase_enso",
        order=order,
        palette=ENSO_COLORS,
        legend=False,
        width=0.5,
        ax=ax1,
    )
    sns.stripplot(
        data=df_enso,
        x="fase_enso",
        y="anomalia_temperatura",
        order=order,
        color="#222222",
        alpha=0.45,
        size=4,
        ax=ax1,
    )
    ax1.axhline(0, color="#333333", ls="--", lw=1.0)
    ax1.set_xlabel("Fase oficial ENSO (NOAA ONI)")
    ax1.set_ylabel("Anomalia térmica mensal (°C)")
    ax1.set_title("Anomalia Térmica em Fortaleza por Fase ENSO", loc="left")

    regime = np.where(
        df["quadra_chuvosa"] == 1,
        "Quadra chuvosa (Fev–Mai)",
        np.where(df["periodo_seco"] == 1, "Período seco/quente (Ago–Nov)", "Transição (Dez–Jan, Jun–Jul)"),
    )
    df_sc = df.assign(regime=regime)
    sns.scatterplot(
        data=df_sc,
        x="temp_media",
        y="umidade_media",
        hue="regime",
        palette={
            "Quadra chuvosa (Fev–Mai)": PALETTE["la_nina"],
            "Período seco/quente (Ago–Nov)": PALETTE["el_nino"],
            "Transição (Dez–Jan, Jun–Jul)": PALETTE["accent"],
        },
        alpha=0.82,
        s=55,
        ax=ax2,
    )
    r_th = float(df["temp_media"].corr(df["umidade_media"]))
    ax2.text(
        0.04,
        0.08,
        f"Pearson r = {r_th:.3f} (n = {len(df)})",
        transform=ax2.transAxes,
        fontsize=9,
        bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor="#CCCCCC"),
    )
    ax2.set_xlabel("Temperatura média mensal (°C)")
    ax2.set_ylabel("Umidade relativa média (%)")
    ax2.set_title("Relação entre Temperatura e Umidade em Fortaleza", loc="left")
    ax2.legend(title="Regime climático", fontsize=8.3, title_fontsize=8.5, loc="upper right")

    add_source_footer(
        fig,
        "Fonte: Base mensal consolidada (INMET A305 + ERA5 calibrado; NOAA CPC ONI 2015-01 a 2026-10).",
    )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "03_clima_distribuicao_enso_umidade.png")
    plt.close(fig)

    summary = {
        "periodo": f"{df['data'].min().strftime('%Y-%m')} a {df['data'].max().strftime('%Y-%m')}",
        "temp_media_geral_c": round(float(df["temp_media"].mean()), 3),
        "temp_max_media_geral_c": round(float(df["temp_max"].mean()), 3),
        "temp_min_media_geral_c": round(float(df["temp_min"].mean()), 3),
        "tendencia_anomalia_c_por_decada": round(slope_decade_c, 3),
        "corr_temp_umidade_pearson": round(r_th, 4),
        "mes_mais_quente_medio": int(sazonal.loc[sazonal["temp_media"].idxmax(), "mes"]),
        "mes_mais_frio_medio": int(sazonal.loc[sazonal["temp_media"].idxmin(), "mes"]),
        "mes_mais_chuvoso_medio": int(sazonal.loc[sazonal["precipitacao_media"].idxmax(), "mes"]),
        "por_fase_enso": por_enso.to_dict(orient="records"),
        "top_5_anomalias_termicas": top_anomalias.head(5).to_dict(orient="records"),
    }
    return summary


if __name__ == "__main__":
    print(json.dumps(run_eda_clima(), indent=2, ensure_ascii=False))
