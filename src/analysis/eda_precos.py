"""Análise Exploratória de Preços e Inflação (IPCA RM Fortaleza e Brasil + Câmbio USD/BRL).

Responde às Perguntas 8, 9, 10 (exploratória) e 11:
- Evolução dos índices de preços de Ar-condicionado (RM Fortaleza 2020–2026; Brasil 2015–2026);
- Inflação acumulada e comparação direta com IPCA Geral, Eletrodomésticos e Ventilador;
- Variação de preços nas fases ENSO e comportamento sazonal mensal;
- Relação exploratória com câmbio USD/BRL e indicadores de demanda.
"""

from __future__ import annotations

import json
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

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


def run_eda_precos(data_path: Path | None = None) -> dict:
    apply_style()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(data_path or (PROCESSED_DIR / "base_mensal_consolidada.parquet"))
    df = df.sort_values("data").reset_index(drop=True)
    df2020 = df[df["ano"] >= 2020].copy().reset_index(drop=True)

    # --- Inflação acumulada 2020-01 a 2026-11 (RM Fortaleza e Brasil) ---
    last = df.iloc[-1]
    acum_2020_2026 = {
        "ipca_geral_rmf_pct": round(float(last["ipca_geral_rmf_idx2020"] - 100.0), 2),
        "ipca_artigos_resid_rmf_pct": round(float(last["ipca_artigos_resid_rmf_idx2020"] - 100.0), 2),
        "ipca_eletro_rmf_pct": round(float(last["ipca_eletro_rmf_idx2020"] - 100.0), 2),
        "ipca_ar_rmf_pct": round(float(last["ipca_ar_rmf_idx2020"] - 100.0), 2),
        "ipca_ventilador_rmf_pct": round(float(last["ipca_ventilador_rmf_idx2020"] - 100.0), 2),
        "ipca_geral_br_pct": round(float(last["ipca_geral_br_idx2020"] - 100.0), 2),
        "ipca_ar_br_pct": round(float(last["ipca_ar_br_idx2020"] - 100.0), 2),
        "preco_real_relativo_ar_rmf_pct": round(float(last["ipca_ar_rmf_real_rel_geral_idx2020"] - 100.0), 2),
    }

    acum_2015_2026 = {
        "ipca_geral_rmf_pct": round(float(last["ipca_geral_rmf_idx2015"] - 100.0), 2),
        "ipca_eletro_rmf_pct": round(float(last["ipca_eletro_rmf_idx2015"] - 100.0), 2),
        "ipca_ventilador_rmf_pct": round(float(last["ipca_ventilador_rmf_idx2015"] - 100.0), 2),
        "ipca_geral_br_pct": round(float(last["ipca_geral_br_idx2015"] - 100.0), 2),
        "ipca_ar_br_pct": round(float(last["ipca_ar_br_idx2015"] - 100.0), 2),
        "preco_real_relativo_ar_br_pct": round(float(last["ipca_ar_br_real_rel_geral_idx2015"] - 100.0), 2),
    }

    # Inflação composta anual (produto mensal)
    def _comp_pct(s: pd.Series) -> float:
        s_ok = s.dropna()
        if s_ok.empty:
            return np.nan
        return float(((1.0 + s_ok / 100.0).prod() - 1.0) * 100.0)

    anual = (
        df.groupby("ano", as_index=False)
        .agg(
            ipca_geral_rmf_ano_pct=("ipca_geral_rmf_mom", _comp_pct),
            ipca_eletro_rmf_ano_pct=("ipca_eletro_rmf_mom", _comp_pct),
            ipca_ar_rmf_ano_pct=("ipca_ar_rmf_mom", _comp_pct),
            ipca_ventilador_rmf_ano_pct=("ipca_ventilador_rmf_mom", _comp_pct),
            ipca_geral_br_ano_pct=("ipca_geral_br_mom", _comp_pct),
            ipca_ar_br_ano_pct=("ipca_ar_br_mom", _comp_pct),
            cambio_medio=("cambio_usd_brl", "mean"),
        )
        .round(2)
    )
    anual.to_csv(RESULTS_DIR / "eda_precos_anual.csv", index=False)

    # Variação mensal média por fase ENSO
    por_enso_rmf2020 = (
        df2020.dropna(subset=["fase_enso"])
        .groupby("fase_enso", as_index=False)
        .agg(
            n_meses=("data", "count"),
            ipca_ar_rmf_mom_medio=("ipca_ar_rmf_mom", "mean"),
            ipca_ar_rmf_mom_mediana=("ipca_ar_rmf_mom", "median"),
            ipca_geral_rmf_mom_medio=("ipca_geral_rmf_mom", "mean"),
            spread_ar_vs_geral_rmf_pp=("ipca_ar_rmf_mom", lambda s: np.nan),
        )
    )
    por_enso_rmf2020["spread_ar_vs_geral_rmf_pp"] = (
        por_enso_rmf2020["ipca_ar_rmf_mom_medio"] - por_enso_rmf2020["ipca_geral_rmf_mom_medio"]
    )
    por_enso_rmf2020 = por_enso_rmf2020.round(3)
    por_enso_rmf2020.to_csv(RESULTS_DIR / "eda_precos_por_enso_rmf2020.csv", index=False)

    por_enso_br2015 = (
        df.dropna(subset=["fase_enso"])
        .groupby("fase_enso", as_index=False)
        .agg(
            n_meses=("data", "count"),
            ipca_ar_br_mom_medio=("ipca_ar_br_mom", "mean"),
            ipca_geral_br_mom_medio=("ipca_geral_br_mom", "mean"),
            ipca_eletro_rmf_mom_medio=("ipca_eletro_rmf_mom", "mean"),
        )
        .round(3)
    )
    por_enso_br2015["spread_ar_vs_geral_br_pp"] = (
        por_enso_br2015["ipca_ar_br_mom_medio"] - por_enso_br2015["ipca_geral_br_mom_medio"]
    ).round(3)
    por_enso_br2015.to_csv(RESULTS_DIR / "eda_precos_por_enso_br2015.csv", index=False)

    # Sazonalidade mensal dos preços
    saz_rmf = (
        df2020.groupby("mes", as_index=False)
        .agg(
            ipca_ar_rmf_mom_medio=("ipca_ar_rmf_mom", "mean"),
            ipca_ar_rmf_mom_mediana=("ipca_ar_rmf_mom", "median"),
            ipca_geral_rmf_mom_medio=("ipca_geral_rmf_mom", "mean"),
        )
        .round(3)
    )
    saz_br = (
        df.groupby("mes", as_index=False)
        .agg(
            ipca_ar_br_mom_medio=("ipca_ar_br_mom", "mean"),
            ipca_eletro_rmf_mom_medio=("ipca_eletro_rmf_mom", "mean"),
        )
        .round(3)
    )
    saz_precos = saz_rmf.merge(saz_br, on="mes")
    saz_precos.to_csv(RESULTS_DIR / "eda_precos_sazonal.csv", index=False)

    # --- FIGURA 08: Evolução acumulada na RM Fortaleza (2020–2026) + Preço real relativo ---
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 7.6), sharex=True, gridspec_kw={"height_ratios": [1.3, 0.9]})

    shade_enso_episodes(ax1, df2020)
    ax1.plot(df2020["data"], df2020["ipca_geral_rmf_idx2020"], color="#222222", lw=2.3, label=f"IPCA Geral RMF (+{acum_2020_2026['ipca_geral_rmf_pct']:.1f}%)")
    ax1.plot(df2020["data"], df2020["ipca_ar_rmf_idx2020"], color=PALETTE["el_nino"], lw=2.4, label=f"IPCA Ar-condicionado RMF (+{acum_2020_2026['ipca_ar_rmf_pct']:.1f}%)")
    ax1.plot(df2020["data"], df2020["ipca_eletro_rmf_idx2020"], color=PALETTE["primary"], lw=1.7, ls="--", label=f"IPCA Eletrodomésticos RMF (+{acum_2020_2026['ipca_eletro_rmf_pct']:.1f}%)")
    ax1.plot(df2020["data"], df2020["ipca_ventilador_rmf_idx2020"], color=PALETTE["teal"], lw=1.6, ls=":", label=f"IPCA Ventilador RMF (+{acum_2020_2026['ipca_ventilador_rmf_pct']:.1f}%)")
    ax1.axhline(100, color="#666666", lw=0.8, ls="--")
    ax1.set_title("RM Fortaleza (2020–2026): Inflação Acumulada de Ar-Condicionado vs Inflação Geral e Substitutos", loc="left")
    ax1.set_ylabel("Número-índice (Jan/2020 = 100)")
    ax1.legend(loc="upper left", ncol=2, fontsize=8.4)

    shade_enso_episodes(ax2, df2020)
    ax2.plot(df2020["data"], df2020["ipca_ar_rmf_real_rel_geral_idx2020"], color=PALETTE["purple"], lw=2.2, label="Preço real relativo do Ar-condicionado / IPCA Geral RMF (Jan/2020 = 100)")
    ax2.axhline(100, color="#222222", lw=1.0, ls="--")
    ax2.fill_between(
        df2020["data"],
        100,
        df2020["ipca_ar_rmf_real_rel_geral_idx2020"],
        where=df2020["ipca_ar_rmf_real_rel_geral_idx2020"] >= 100,
        color=PALETTE["el_nino"],
        alpha=0.18,
    )
    ax2.fill_between(
        df2020["data"],
        100,
        df2020["ipca_ar_rmf_real_rel_geral_idx2020"],
        where=df2020["ipca_ar_rmf_real_rel_geral_idx2020"] < 100,
        color=PALETTE["teal"],
        alpha=0.18,
    )
    ax2.set_title("Preço Relativo Real do Ar-Condicionado na RM Fortaleza (>100 = Acima da Inflação Geral)", loc="left")
    ax2.set_ylabel("Índice relativo (Jan/2020 = 100)")
    ax2.legend(loc="lower left", fontsize=8.5)
    format_date_axis(ax2, 1)

    add_source_footer(
        fig,
        "Fonte: IBGE IPCA Tabela 7060 (RM Fortaleza N7[2301], subitem 3201002.Ar-condicionado disponível a partir de jan/2020) e NOAA CPC (ONI).",
    )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "08_precos_ipca_fortaleza_acumulado.png")
    plt.close(fig)

    # --- FIGURA 09: Série longa 2015–2026 (IPCA Ar-condicionado Brasil vs IPCA Geral BR vs Câmbio USD/BRL) ---
    fig, ax1 = plt.subplots(figsize=(13, 5.2))
    shade_enso_episodes(ax1, df)
    ax1.plot(df["data"], df["ipca_geral_br_idx2015"], color="#222222", lw=2.2, label=f"IPCA Geral Brasil (+{acum_2015_2026['ipca_geral_br_pct']:.1f}%)")
    ax1.plot(df["data"], df["ipca_ar_br_idx2015"], color=PALETTE["el_nino"], lw=2.3, label=f"IPCA Ar-condicionado Brasil (+{acum_2015_2026['ipca_ar_br_pct']:.1f}%)")
    ax1.plot(df["data"], df["ipca_eletro_rmf_idx2015"], color=PALETTE["primary"], lw=1.7, ls="--", label=f"IPCA Eletrodomésticos RM Fortaleza (+{acum_2015_2026['ipca_eletro_rmf_pct']:.1f}%)")
    ax1.set_ylabel("Número-índice (Jan/2015 = 100)")
    ax1.set_title("Longo Prazo (2015–2026): IPCA Ar-Condicionado (Brasil), Eletrodomésticos (RMF) e Câmbio USD/BRL", loc="left")

    ax2 = ax1.twinx()
    ax2.grid(False)
    ax2.spines["top"].set_visible(False)
    ax2.plot(df["data"], df["cambio_usd_brl"], color=PALETTE["accent"], lw=1.7, alpha=0.8, ls="-.", label="Câmbio comercial USD/BRL (R$, eixo dir.)")
    ax2.set_ylabel("Câmbio USD/BRL (R$)", color=PALETTE["accent"])

    l1, lb1 = ax1.get_legend_handles_labels()
    l2, lb2 = ax2.get_legend_handles_labels()
    ax1.legend(l1 + l2, lb1 + lb2, loc="upper left", ncol=2, fontsize=8.3)
    format_date_axis(ax1, 1)

    add_source_footer(
        fig,
        "Fonte: IBGE IPCA (Tabelas 1419 e 7060 — série de Ar-condicionado disponível desde 2015 apenas no recorte Brasil; RMF inicia em 2020), IPEADATA (BM12_ERV12) e NOAA ONI.",
    )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "09_precos_ipca_br_cambio_longo_prazo.png")
    plt.close(fig)

    # --- FIGURA 10: Sazonalidade mensal dos preços e relação exploratória Demanda × Preços ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.9))
    x = np.arange(1, 13)

    colors_bar = [PALETTE["el_nino"] if v >= 0 else PALETTE["teal"] for v in saz_precos["ipca_ar_rmf_mom_medio"]]
    ax1.bar(x - 0.18, saz_precos["ipca_ar_rmf_mom_medio"], width=0.36, color=colors_bar, alpha=0.85, label="Ar-condicionado RMF (2020–2026)")
    ax1.plot(x + 0.18, saz_precos["ipca_ar_br_mom_medio"], color=PALETTE["primary"], marker="o", lw=2.0, label="Ar-condicionado Brasil (2015–2026)")
    ax1.axhline(0, color="#222222", lw=0.9)
    ax1.set_xticks(x)
    ax1.set_xticklabels(MESES_PT)
    ax1.set_ylabel("Variação mensal média (%)")
    ax1.set_title("Sazonalidade Mensal dos Preços de Ar-Condicionado", loc="left")
    ax1.legend(loc="upper left", fontsize=8.4)

    # Dispersão exploratória: Interesse de busca (CE) × Inflação 12m de Ar-condicionado (RM Fortaleza)
    df_p12 = df2020.dropna(subset=["ipca_ar_rmf_acum12m", "fase_enso"]).copy()
    for phase in ["La Niña", "Neutro", "El Niño"]:
        sub = df_p12[df_p12["fase_enso"] == phase]
        ax2.scatter(
            sub["interesse_ar"],
            sub["ipca_ar_rmf_acum12m"],
            color=ENSO_COLORS[phase],
            alpha=0.82,
            s=55,
            label=f"{phase} (n={len(sub)})",
        )
    ax2.axhline(0, color="#444444", lw=0.9, ls="--")
    r_dp = float(df_p12["interesse_ar"].corr(df_p12["ipca_ar_rmf_acum12m"]))
    ax2.text(
        0.04,
        0.88,
        f"Pearson r = {r_dp:.3f} (n = {len(df_p12)})",
        transform=ax2.transAxes,
        fontsize=9,
        bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor="#CCCCCC"),
    )
    ax2.set_xlabel("Interesse de busca 'ar condicionado' — Ceará (0–100)")
    ax2.set_ylabel("IPCA Ar-condicionado RMF — Acumulado 12m (%)")
    ax2.set_title("Relação Exploratória: Demanda de Busca (CE) × Inflação 12m (RMF)", loc="left")
    ax2.legend(loc="lower right", fontsize=8.5)

    add_source_footer(
        fig,
        "Fonte: IBGE IPCA (RM Fortaleza 2020–2026; Brasil 2015–2026), Google Trends (BR-CE) e NOAA CPC (ONI). Correlação exploratória não implica causalidade.",
    )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "10_precos_sazonalidade_e_demanda.png")
    plt.close(fig)

    summary = {
        "acumulado_2020_01_a_2026_11": acum_2020_2026,
        "acumulado_2015_01_a_2026_11": acum_2015_2026,
        "por_fase_enso_rmf_2020_2026": por_enso_rmf2020.to_dict(orient="records"),
        "por_fase_enso_br_2015_2026": por_enso_br2015.to_dict(orient="records"),
        "mes_maior_alta_media_ar_rmf": int(saz_precos.loc[saz_precos["ipca_ar_rmf_mom_medio"].idxmax(), "mes"]),
        "mes_maior_queda_media_ar_rmf": int(saz_precos.loc[saz_precos["ipca_ar_rmf_mom_medio"].idxmin(), "mes"]),
        "corr_exploratoria_busca_vs_ipca12m_rmf": round(r_dp, 4),
    }
    return summary


if __name__ == "__main__":
    print(json.dumps(run_eda_precos(), indent=2, ensure_ascii=False))
