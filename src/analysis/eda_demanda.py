"""Análise Exploratória de Demanda (Google Trends BR-CE, IBGE PMC Ceará e Contexto ZFM/Eletros).

Responde às Perguntas 4, 5, 6, 7 e (na dimensão de busca/demanda) às Perguntas 12 e 13:
- Evolução mensal e anual do interesse de busca vs volume de vendas de eletrodomésticos no Ceará;
- Sazonalidade da procura vs ciclo térmico de Fortaleza;
- Comparação de demanda entre fases ENSO (bruta e dessazonalizada);
- Comparação de interesse por tecnologia (Inverter vs Convencional) e BTUs (9k, 12k, 18k);
- Contexto nacional da indústria (Produção e Saída ZFM — Eletros/Suframa 2022–2026).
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


def run_eda_demanda(data_path: Path | None = None) -> dict:
    apply_style()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(data_path or (PROCESSED_DIR / "base_mensal_consolidada.parquet"))
    df = df.sort_values("data").reset_index(drop=True)

    # Desvio sazonal do interesse de busca (remove efeito de mês civil para comparação limpa por ENSO)
    media_mes_gt = df.groupby("mes")["interesse_ar"].transform("mean")
    df["interesse_ar_desvio_sazonal_pct"] = ((df["interesse_ar"] / media_mes_gt) - 1.0) * 100.0

    # --- Tabelas-resumo ---
    anual = (
        df.groupby("ano", as_index=False)
        .agg(
            interesse_ar_ce_medio=("interesse_ar", "mean"),
            interesse_ar_ce_max=("interesse_ar", "max"),
            interesse_ar_br_medio=("interesse_ar_br", "mean"),
            pmc_vol_eletro_ce=("pmc_volume_eletro_ce_idx", "mean"),
            pmc_rec_eletro_ce=("pmc_receita_eletro_ce_idx", "mean"),
            comp_inverter=("comp_tec_inverter_ce", "mean"),
            comp_convencional=("comp_tec_convencional_ce", "mean"),
            comp_9000=("comp_btu_9000_ce", "mean"),
            comp_12000=("comp_btu_12000_ce", "mean"),
            comp_18000=("comp_btu_18000_ce", "mean"),
        )
        .round(2)
    )
    anual.to_csv(RESULTS_DIR / "eda_demanda_anual.csv", index=False)

    sazonal = (
        df.groupby("mes", as_index=False)
        .agg(
            temp_media=("temp_media", "mean"),
            temp_max=("temp_max", "mean"),
            interesse_ar_ce=("interesse_ar", "mean"),
            interesse_ar_br=("interesse_ar_br", "mean"),
            interesse_instalacao_ce=("interesse_instalacao_ce", "mean"),
            pmc_vol_eletro_ce=("pmc_volume_eletro_ce_idx", "mean"),
            pmc_vol_mov_eletro_ce=("pmc_volume_mov_eletro_ce_idx", "mean"),
        )
        .round(2)
    )
    sazonal.to_csv(RESULTS_DIR / "eda_demanda_sazonal.csv", index=False)

    por_enso = (
        df.dropna(subset=["fase_enso"])
        .groupby("fase_enso", as_index=False)
        .agg(
            n_meses=("data", "count"),
            interesse_ar_medio=("interesse_ar", "mean"),
            interesse_ar_mediana=("interesse_ar", "median"),
            interesse_ar_dp=("interesse_ar", "std"),
            desvio_sazonal_gt_pct=("interesse_ar_desvio_sazonal_pct", "mean"),
            pmc_vol_eletro_ce_idx=("pmc_volume_eletro_ce_idx", "mean"),
            pmc_vol_eletro_ce_yoy=("pmc_volume_eletro_ce_yoy_pct", "mean"),
        )
        .round(2)
    )
    por_enso.to_csv(RESULTS_DIR / "eda_demanda_por_enso.csv", index=False)

    top_picos = (
        df.nlargest(10, "interesse_ar")[
            ["data", "interesse_ar", "interesse_ar_br", "pmc_volume_eletro_ce_idx", "temp_media", "anomalia_temperatura", "oni", "fase_enso"]
        ]
        .assign(data=lambda x: x["data"].dt.strftime("%Y-%m"))
        .round(2)
    )
    top_picos.to_csv(RESULTS_DIR / "eda_demanda_top_picos.csv", index=False)

    # --- FIGURA 04: Evolução da demanda (Google Trends BR-CE vs PMC Eletrodomésticos Ceará) ---
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 7.6), sharex=True)

    shade_enso_episodes(ax1, df)
    ax1.plot(df["data"], df["interesse_ar"], color=PALETTE["primary"], lw=2.1, label="Google Trends: 'ar condicionado' — Ceará (BR-CE, 0–100)")
    ax1.plot(df["data"], df["interesse_ar_br"], color=PALETTE["teal"], lw=1.4, ls="--", alpha=0.85, label="Google Trends: 'ar condicionado' — Brasil (BR, 0–100)")
    offsets = [(-18, 6), (12, 8), (-34, -2)]
    for (_, r), (dx, dy) in zip(df.nlargest(3, "interesse_ar").iterrows(), offsets):
        ax1.annotate(
            f"{r['data'].strftime('%b/%y')} ({int(r['interesse_ar'])})",
            xy=(r["data"], r["interesse_ar"]),
            xytext=(dx, dy),
            textcoords="offset points",
            ha="center",
            fontsize=8,
            fontweight="bold",
            color=PALETTE["primary"],
        )
    ax1.set_ylim(5, 112)
    ax1.set_title("Interesse Relativo de Pesquisa por Ar-Condicionado (Ceará vs Brasil) sob Episódios ENSO", loc="left")
    ax1.set_ylabel("Índice relativo (0–100)")
    ax1.legend(loc="upper left", ncol=2, fontsize=8.4)

    shade_enso_episodes(ax2, df)
    ax2.plot(df["data"], df["pmc_volume_eletro_ce_idx"], color=PALETTE["accent"], lw=1.4, alpha=0.65, label="PMC Eletrodomésticos CE — Volume mensal (2022=100)")
    ax2.plot(
        df["data"],
        df["pmc_volume_eletro_ce_idx"].rolling(12, center=True).mean(),
        color=PALETTE["primary"],
        lw=2.3,
        label="Tendência (média móvel 12 meses)",
    )
    ax2.axvline(pd.Timestamp("2020-04-01"), color="#555555", ls=":", lw=1.2)
    ax2.text(pd.Timestamp("2020-05-15"), 58, "Choque COVID-19\n(fechamento lojas)", fontsize=8, color="#444444")
    ax2.set_title("Comércio Varejista de Eletrodomésticos no Ceará — IBGE PMC (Proxy Estadual Setorial)", loc="left")
    ax2.set_ylabel("Número-índice (2022 = 100)")
    ax2.legend(loc="upper right", ncol=2, fontsize=8.4)
    format_date_axis(ax2, 1)

    add_source_footer(
        fig,
        "Fonte: Google Trends (BR-CE e BR; interesse relativo de busca, não equivale a vendas efetivas), IBGE PMC Tabela 8883 (Ceará até out/2026) e NOAA CPC (ONI).",
    )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "04_demanda_trends_pmc_enso.png")
    plt.close(fig)

    # --- FIGURA 05: Sazonalidade comparada (Clima vs Interesse de Busca vs Varejo Eletro CE) ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.9))
    x = np.arange(1, 13)

    ax1.bar(x, sazonal["interesse_ar_ce"], color=PALETTE["primary"], alpha=0.72, label="Interesse busca 'ar condicionado' (BR-CE)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(MESES_PT)
    ax1.set_ylabel("Índice médio Google Trends (0–100)", color=PALETTE["primary"])
    ax1.set_title("Sazonalidade: Interesse de Busca (CE) vs Temperatura Máxima (Fortaleza)", loc="left")

    ax1_r = ax1.twinx()
    ax1_r.grid(False)
    ax1_r.spines["top"].set_visible(False)
    ax1_r.plot(x, sazonal["temp_max"], color=PALETTE["el_nino"], marker="o", lw=2.3, label="Temp. máxima média Fortaleza (°C)")
    ax1_r.set_ylabel("Temperatura máxima média (°C)", color=PALETTE["el_nino"])
    l1, lb1 = ax1.get_legend_handles_labels()
    l2, lb2 = ax1_r.get_legend_handles_labels()
    ax1.legend(l1 + l2, lb1 + lb2, loc="upper left", fontsize=8.3)

    ax2.bar(x, sazonal["pmc_vol_eletro_ce"], color=PALETTE["accent"], alpha=0.75, label="PMC Volume Eletrodomésticos CE (2022=100)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(MESES_PT)
    ax2.set_ylabel("Índice médio PMC Volume (2022=100)", color=PALETTE["accent"])
    ax2.set_title("Sazonalidade: Volume de Vendas Eletrodomésticos (CE) vs Temperatura", loc="left")
    ax2_r = ax2.twinx()
    ax2_r.grid(False)
    ax2_r.spines["top"].set_visible(False)
    ax2_r.plot(x, sazonal["temp_media"], color=PALETTE["el_nino"], marker="s", lw=2.2, label="Temp. média Fortaleza (°C)")
    ax2_r.set_ylabel("Temperatura média (°C)", color=PALETTE["el_nino"])
    l3, lb3 = ax2.get_legend_handles_labels()
    l4, lb4 = ax2_r.get_legend_handles_labels()
    ax2.legend(l3 + l4, lb3 + lb4, loc="upper left", fontsize=8.3)

    add_source_footer(
        fig,
        "Fonte: Médias mensais 2015–2026 (Google Trends BR-CE, IBGE PMC Ceará e clima consolidado Fortaleza). Note o pico comercial de nov–dez (Black Friday/Natal).",
    )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "05_demanda_sazonalidade_clima_procura.png")
    plt.close(fig)

    # --- FIGURA 06: Comparativo de tecnologia (Inverter vs Convencional) e BTUs (9k/12k/18k) ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.9))

    ax1.plot(df["data"], df["comp_tec_inverter_ce"].rolling(3).mean(), color=PALETTE["teal"], lw=2.3, label="Ar condicionado inverter (MM3)")
    ax1.plot(df["data"], df["comp_tec_convencional_ce"].rolling(3).mean(), color=PALETTE["muted"], lw=2.0, ls="--", label="Ar condicionado convencional (MM3)")
    ax1.set_title("Busca por Tecnologia no Ceará (Mesma Escala 0–100)", loc="left")
    ax1.set_ylabel("Índice relativo comparativo (0–100)")
    ax1.legend(loc="upper left", fontsize=8.8)
    format_date_axis(ax1, 2)

    ax2.plot(df["data"], df["comp_btu_9000_ce"].rolling(3).mean(), color=PALETTE["la_nina"], lw=2.1, label="9.000 BTUs (MM3)")
    ax2.plot(df["data"], df["comp_btu_12000_ce"].rolling(3).mean(), color=PALETTE["primary"], lw=2.3, label="12.000 BTUs (MM3)")
    ax2.plot(df["data"], df["comp_btu_18000_ce"].rolling(3).mean(), color=PALETTE["accent"], lw=1.9, ls="--", label="18.000 BTUs (MM3)")
    ax2.set_title("Busca por Capacidade Térmica no Ceará (Mesma Escala 0–100)", loc="left")
    ax2.set_ylabel("Índice relativo comparativo (0–100)")
    ax2.legend(loc="upper left", fontsize=8.8)
    format_date_axis(ax2, 2)

    add_source_footer(
        fig,
        "Fonte: Google Trends (consultas comparativas conjuntas em BR-CE, 2015-01 a 2026-11, média móvel 3 meses). Reflete interesse de busca, não preço nem vendas unitárias.",
    )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "06_demanda_comparativo_btu_tecnologia.png")
    plt.close(fig)

    # --- FIGURA 07: Contexto Nacional Eletros/Suframa ZFM (2022–06/2026) ---
    df_zfm = df.dropna(subset=["zfm_split_producao"]).copy()
    fig, ax = plt.subplots(figsize=(12.2, 4.8))
    shade_enso_episodes(ax, df_zfm)
    ax.plot(df_zfm["data"], df_zfm["zfm_split_producao"] / 1000.0, color=PALETTE["primary"], lw=2.2, marker="o", ms=3.5, label="Produção ZFM — AC Split (mil un.)")
    ax.plot(df_zfm["data"], df_zfm["zfm_split_saida"] / 1000.0, color=PALETTE["accent"], lw=2.0, ls="--", marker="s", ms=3.2, label="Saída ZFM — AC Split (mil un.)")
    ax.set_title("Contexto Nacional de Oferta: Produção e Saída Mensal de AC Split na ZFM (2022–1S/2026)", loc="left")
    ax.set_ylabel("Milhares de unidades / mês")
    ax.legend(loc="upper left", ncol=2, fontsize=8.8)
    format_date_axis(ax, 1)

    add_source_footer(
        fig,
        "Fonte: Eletros / Suframa (Relatório Semestral 1S/2026, NCM 8415.10.11). ATENÇÃO: Dados estritamente nacionais (Brasil/ZFM), usados como contexto de oferta industrial.",
    )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "07_demanda_contexto_nacional_zfm.png")
    plt.close(fig)

    # Participação média no painel comparativo (2020-2026 vs 2015-2019)
    btu_recent = df[df["ano"] >= 2020][["comp_btu_9000_ce", "comp_btu_12000_ce", "comp_btu_18000_ce"]].mean()
    btu_share = (btu_recent / btu_recent.sum() * 100.0).round(1).to_dict()
    tec_recent = df[df["ano"] >= 2020][["comp_tec_inverter_ce", "comp_tec_convencional_ce"]].mean()
    tec_share = (tec_recent / tec_recent.sum() * 100.0).round(1).to_dict()

    summary = {
        "mes_maior_busca_ce": int(sazonal.loc[sazonal["interesse_ar_ce"].idxmax(), "mes"]),
        "mes_menor_busca_ce": int(sazonal.loc[sazonal["interesse_ar_ce"].idxmin(), "mes"]),
        "mes_maior_pmc_eletro_ce": int(sazonal.loc[sazonal["pmc_vol_eletro_ce"].idxmax(), "mes"]),
        "mes_menor_pmc_eletro_ce": int(sazonal.loc[sazonal["pmc_vol_eletro_ce"].idxmin(), "mes"]),
        "top_5_picos_busca_ce": top_picos.head(5).to_dict(orient="records"),
        "por_fase_enso": por_enso.to_dict(orient="records"),
        "participacao_relativa_busca_btu_2020_2026_pct": btu_share,
        "participacao_relativa_busca_tecnologia_2020_2026_pct": tec_share,
        "zfm_split_anuais": {
            str(yr): int(df_zfm.loc[df_zfm["ano"] == yr, "zfm_split_producao"].sum())
            for yr in [2022, 2023, 2024, 2025, 2026]
        },
    }
    return summary


if __name__ == "__main__":
    print(json.dumps(run_eda_demanda(), indent=2, ensure_ascii=False))
