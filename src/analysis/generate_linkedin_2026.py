"""Gera pacote de 4 visualizações de alta legibilidade otimizadas para LinkedIn
com foco específico no impacto do calor e do El Niño em 2026 no Ceará / Fortaleza.
"""

from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.extraction.config import PROCESSED_DIR, REPORTS_DIR, RESULTS_DIR
from src.analysis.plot_style import MESES_PT, PALETTE, add_source_footer, apply_style

OUT_DIR = REPORTS_DIR / "linkedin_2026"


def generate_linkedin_2026_pack() -> list[Path]:
    apply_style()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(PROCESSED_DIR / "base_mensal_consolidada.parquet").sort_values("data").reset_index(drop=True)
    df_lags = pd.read_csv(RESULTS_DIR / "stat_defasagens.csv")

    created: list[Path] = []

    # =========================================================================
    # SLIDE 1: 2026 em Dois Atos (Mês a Mês 2026 vs 2025 + Anomalia + ONI)
    # =========================================================================
    d25 = df[(df["ano"] == 2025) & (df["mes"] <= 11)].set_index("mes")
    d26 = df[df["ano"] == 2026].set_index("mes")
    months = np.arange(1, 12)
    m_labels = MESES_PT[:11]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12.5, 7.6), sharex=True, gridspec_kw={"height_ratios": [1.35, 0.95]})

    # Sombreamento do 2º semestre (El Niño forte)
    ax1.axvspan(6.5, 11.6, color=PALETTE["el_nino"], alpha=0.09, lw=0)
    ax2.axvspan(6.5, 11.6, color=PALETTE["el_nino"], alpha=0.09, lw=0)

    w = 0.36
    ax1.bar(months - w / 2, d25["interesse_ar"], width=w, color="#B0BEC5", label="2025 — Busca 'ar condicionado' Ceará (0–100)")
    b26 = ax1.bar(months + w / 2, d26["interesse_ar"], width=w, color=PALETTE["primary"], label="2026 — Busca 'ar condicionado' Ceará (0–100)")
    # Destaca nov/2026 em vermelho coral
    b26[-1].set_color(PALETTE["el_nino"])

    # Anotações de destaque
    ax1.text(3.5, 92, "1º Semestre 2026: Estável (-2,1% vs 2025)\nClima neutro no início do ano", fontsize=9.5, ha="center",
             bbox=dict(boxstyle="round,pad=0.4", facecolor="#F8F9FA", edgecolor="#CBD5E1"))
    ax1.text(8.8, 92, "2º Semestre 2026: +27,4% vs 2025\nEl Niño forte (ONI +1,80 → +2,73)", fontsize=9.5, ha="center", fontweight="bold", color="#9B1C1C",
             bbox=dict(boxstyle="round,pad=0.4", facecolor="#FEF2F2", edgecolor="#FCA5A5"))

    for m_idx, pct_txt in [(9, "+23%"), (10, "+15%"), (11, "+72%\n(Recorde!)")]:
        val = float(d26.loc[m_idx, "interesse_ar"])
        ax1.annotate(
            pct_txt,
            xy=(m_idx + w / 2, val),
            xytext=(0, 6),
            textcoords="offset points",
            ha="center",
            fontsize=8.8,
            fontweight="bold",
            color="#9B1C1C" if m_idx == 11 else PALETTE["primary"],
        )

    ax1.set_ylim(0, 122)
    ax1.set_ylabel("Índice Google Trends CE (0–100)")
    ax1.set_title("2026 em Dois Atos no Ceará: Calor + El Niño Levam Procura por Ar-Condicionado ao Recorde", loc="left", fontsize=13)
    ax1.legend(loc="upper left", fontsize=9)

    # Painel inferior: Anomalia térmica Fortaleza + ONI 2026
    bar_c = [PALETTE["el_nino"] if v >= 0 else PALETTE["la_nina"] for v in d26["anomalia_temperatura"]]
    ax2.bar(months, d26["anomalia_temperatura"], width=0.5, color=bar_c, alpha=0.85, label="Anomalia térmica Fortaleza 2026 (°C)")
    ax2.axhline(0, color="#222222", lw=0.9)
    ax2.set_ylabel("Anomalia térmica (°C)", color=PALETTE["el_nino"])
    ax2.set_ylim(-0.6, 1.48)
    ax2.annotate("Nov/26: 29,18 °C médio\n30/30 dias ≥32 °C", xy=(11, 1.03), xytext=(10.75, 1.24),
                 ha="center", arrowprops=dict(arrowstyle="->", color="#9B1C1C", lw=1.2), fontsize=8.6, fontweight="bold", color="#9B1C1C",
                 bbox=dict(boxstyle="round,pad=0.25", facecolor="#FEF2F2", edgecolor="#FCA5A5"))

    ax2_r = ax2.twinx()
    ax2_r.grid(False)
    ax2_r.spines["top"].set_visible(False)
    valid_oni = d26["oni"].dropna()
    ax2_r.plot(valid_oni.index, valid_oni.values, color="#111111", marker="o", lw=2.3, ls="--", label="NOAA ONI 2026 (°C, eixo dir.)")
    ax2_r.axhline(0.5, color="#D64541", ls=":", lw=1.1, label="Limiar El Niño (+0,5 °C)")
    ax2_r.set_ylabel("Índice NOAA ONI (°C)")
    ax2_r.set_ylim(-0.8, 3.2)

    l1, lb1 = ax2.get_legend_handles_labels()
    l2, lb2 = ax2_r.get_legend_handles_labels()
    ax2.legend(l1 + l2, lb1 + lb2, loc="upper left", fontsize=8.5, ncol=2)
    ax2.set_xticks(months)
    ax2.set_xticklabels(m_labels, fontsize=10)

    add_source_footer(
        fig,
        "Fonte: Google Trends (BR-CE; interesse relativo de busca, não equivale a vendas), ECMWF ERA5 calibrado em Fortaleza (r=0,964 vs INMET A305) e NOAA CPC (ONI até out/2026).",
    )
    fig.tight_layout()
    p1 = OUT_DIR / "01_linkedin_2026_calor_vs_busca_ce.png"
    fig.savefig(p1)
    plt.close(fig)
    created.append(p1)

    # =========================================================================
    # SLIDE 2: 2026 vs Anos Anteriores (Mesma Janela) — Ceará Descola do Brasil
    # =========================================================================
    gt_yr = df[(df["mes"] <= 11) & (df["ano"] >= 2021)].groupby("ano", as_index=False).agg(
        ce=("interesse_ar", "mean"),
        br=("interesse_ar_br", "mean"),
    )
    pmc_yr = df[(df["mes"] <= 10) & (df["ano"] >= 2022)].groupby("ano", as_index=False).agg(
        ce=("pmc_volume_eletro_ce_idx", "mean"),
        br=("pmc_volume_eletro_br_idx", "mean"),
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.4))

    x1 = np.arange(len(gt_yr))
    c_ce = [PALETTE["el_nino"] if y == 2026 else PALETTE["primary"] for y in gt_yr["ano"]]
    ax1.bar(x1 - 0.18, gt_yr["ce"], width=0.36, color=c_ce, label="Ceará (BR-CE)")
    ax1.bar(x1 + 0.18, gt_yr["br"], width=0.36, color="#94A3B8", label="Brasil (BR)")
    for i, r in gt_yr.iterrows():
        ax1.text(i - 0.18, r["ce"] + 1.1, f"{r['ce']:.1f}", ha="center", fontsize=8.8, fontweight="bold" if r["ano"] == 2026 else "normal")
        ax1.text(i + 0.18, r["br"] + 1.1, f"{r['br']:.1f}", ha="center", fontsize=8.2, color="#475569")
    ax1.set_xticks(x1)
    ax1.set_xticklabels(gt_yr["ano"].astype(str), fontsize=10)
    ax1.set_ylim(0, 62)
    ax1.set_ylabel("Índice médio Google Trends (Jan–Nov)")
    ax1.set_title("Busca por Ar-Condicionado (Jan–Nov): 2026 é Recorde no Ceará", loc="left", fontsize=11.5)
    ax1.legend(loc="upper left", fontsize=9)

    x2 = np.arange(len(pmc_yr))
    c_pmc = [PALETTE["el_nino"] if y == 2026 else PALETTE["teal"] for y in pmc_yr["ano"]]
    ax2.bar(x2 - 0.18, pmc_yr["ce"], width=0.36, color=c_pmc, label="Eletrodomésticos Ceará (PMC)")
    ax2.bar(x2 + 0.18, pmc_yr["br"], width=0.36, color="#94A3B8", label="Eletrodomésticos Brasil (PMC)")
    for i, r in pmc_yr.iterrows():
        ax2.text(i - 0.18, r["ce"] + 1.8, f"{r['ce']:.1f}", ha="center", fontsize=8.8, fontweight="bold" if r["ano"] == 2026 else "normal")
        ax2.text(i + 0.18, r["br"] + 1.8, f"{r['br']:.1f}", ha="center", fontsize=8.2, color="#475569")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(pmc_yr["ano"].astype(str), fontsize=10)
    ax2.set_ylim(0, 142)
    ax2.set_ylabel("Índice médio de volume (2022 = 100; Jan–Out)")
    ax2.set_title("Varejo de Eletrodomésticos (Jan–Out): Ceará +9,3% YoY em 2026", loc="left", fontsize=11.5)
    ax2.legend(loc="upper left", fontsize=9)

    add_source_footer(
        fig,
        "Fonte: Google Trends (Jan–Nov cada ano) e IBGE PMC Tabela 8883 (Jan–Out cada ano). Comparação na mesma janela mensal; PMC representa o setor de eletrodomésticos no Ceará.",
    )
    fig.tight_layout()
    p2 = OUT_DIR / "02_linkedin_2026_ranking_anos_ce_vs_br.png"
    fig.savefig(p2)
    plt.close(fig)
    created.append(p2)

    # =========================================================================
    # SLIDE 3: O Paradoxo de 2026 — Demanda Recorde com Preço em Queda em Fortaleza
    # =========================================================================
    df20 = df[df["ano"] >= 2020].copy()
    fig, ax1 = plt.subplots(figsize=(12.8, 5.6))

    # Destaca os 3 regimes no fundo
    ax1.axvspan(pd.Timestamp("2020-08-01"), pd.Timestamp("2022-06-30"), color=PALETTE["la_nina"], alpha=0.10, lw=0)
    ax1.axvspan(pd.Timestamp("2023-06-01"), pd.Timestamp("2024-05-31"), color=PALETTE["el_nino"], alpha=0.12, lw=0)
    ax1.axvspan(pd.Timestamp("2025-05-01"), pd.Timestamp("2026-11-30"), color=PALETTE["teal"], alpha=0.10, lw=0)

    ax1.plot(df20["data"], df20["ipca_geral_rmf_idx2020"], color="#111111", lw=2.4, label="IPCA Geral RM Fortaleza (+48,4% desde 2020 | +5,1% em 2026)")
    ax1.plot(df20["data"], df20["ipca_ar_rmf_idx2020"], color=PALETTE["el_nino"], lw=2.8, label="IPCA Ar-Condicionado RM Fortaleza (+31,3% desde 2020 | -0,3% em 2026)")

    ax1.text(pd.Timestamp("2021-07-01"), 144, "1. 2020–2022 (La Niña)\nChoque cambial/pandemia\npuxa preços", ha="center", fontsize=8.8,
             bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor="#94A3B8"))
    ax1.text(pd.Timestamp("2023-12-01"), 145, "2. 2023–2024 (El Niño)\nDemanda + Preços sobem\njuntos (+6,5% reais)", ha="center", fontsize=8.8, fontweight="bold", color="#9B1C1C",
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#FEF2F2", edgecolor="#FCA5A5"))
    ax1.text(pd.Timestamp("2026-01-15"), 116, "3. 2025–2026 (Pós-boom ZFM)\n12,2 mi de splits fabricados (24–25)\nseguram preço mesmo com busca recorde!", ha="center", fontsize=8.8, fontweight="bold", color="#0F766E",
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#F0FDFA", edgecolor="#5EEAD4"))

    ax1.set_ylim(90, 155)
    ax1.set_ylabel("Número-índice acumulado (Jan/2020 = 100)")
    ax1.set_title("O Paradoxo de 2026 em Fortaleza: Procura Recorde, mas Preço do Ar-Condicionado Caiu (-0,3% no ano)", loc="left", fontsize=12.5)
    ax1.legend(loc="lower right", fontsize=9)

    add_source_footer(
        fig,
        "Fonte: IBGE IPCA Tabela 7060 (RM Fortaleza N7[2301], subitem 3201002.Ar-condicionado) e Eletros/Suframa (Produção ZFM Split 2024-2025). Jan–Nov/2026: AR -0,26% vs IPCA Geral +5,06%.",
    )
    fig.tight_layout()
    p3 = OUT_DIR / "03_linkedin_2026_paradoxo_precos_rmf.png"
    fig.savefig(p3)
    plt.close(fig)
    created.append(p3)

    # =========================================================================
    # SLIDE 4: O Insight de Lead Time (ONI antecipa a demanda em 2 meses)
    # =========================================================================
    fig, ax = plt.subplots(figsize=(12.2, 5.4))
    curves = [
        ("ONI(t-k) → Busca dessazonalizada CE(t)", "NOAA ONI → Busca Ar-Condicionado CE (Pico em Lag 2: r = +0,51)", PALETTE["el_nino"], "o", 2.8),
        ("Anomalia térmica(t-k) → Busca dessazonalizada CE(t)", "Calor local Fortaleza → Busca CE (Reação imediata Lag 0: r = +0,47)", PALETTE["primary"], "s", 2.5),
        ("Câmbio YoY(t-k) → IPCA Ar-condicionado RMF 12m(t)", "Câmbio USD/BRL → IPCA Ar-Condicionado RMF (Repasse Lag 3: r = +0,41)", PALETTE["purple"], "^", 2.3),
        ("ONI(t-k) → Anomalia térmica Fortaleza(t)", "NOAA ONI → Temperatura Fortaleza (Pico em Lag 3: r = +0,35)", PALETTE["accent"], "D", 2.0),
    ]
    for rel, lbl, col, mk, lw in curves:
        sub = df_lags[df_lags["relacao"] == rel]
        ax.plot(sub["lag_meses"], sub["pearson_r"], label=lbl, color=col, marker=mk, ms=7.5, lw=lw)

    ax.annotate(
        "Janela de 60 dias para o varejo\nprogramar compras na ZFM!",
        xy=(2, 0.5108),
        xytext=(1.15, 0.555),
        arrowprops=dict(arrowstyle="->", color=PALETTE["el_nino"], lw=1.6),
        fontsize=9.5,
        fontweight="bold",
        color="#9B1C1C",
        bbox=dict(boxstyle="round,pad=0.38", facecolor="#FEF2F2", edgecolor="#FCA5A5"),
    )
    ax.axhline(0, color="#333333", ls="--", lw=0.9)
    ax.set_xticks([0, 1, 2, 3])
    ax.set_xticklabels(["Lag 0\n(mesmo mês)", "Lag 1\n(1 mês antes)", "Lag 2\n(2 meses antes)", "Lag 3\n(3 meses antes)"], fontsize=10)
    ax.set_ylim(-0.05, 0.63)
    ax.set_ylabel("Correlação de Pearson (r) — séries dessazonalizadas")
    ax.set_title("Indicador Antecedente para o Varejo: O ONI Antecipa a Demanda no Ceará em 2 Meses", loc="left", fontsize=12.5)
    ax.legend(loc="lower left", fontsize=8.9)

    add_source_footer(
        fig,
        "Fonte: Base consolidada 2015–2026 (n=140–143). Robustez confirmada excluindo 2026 (ONI lag 2: r=+0,509, p<0,0001) e na A305 pura (calor lag 0: r=+0,536).",
    )
    fig.tight_layout()
    p4 = OUT_DIR / "04_linkedin_2026_leadtime_oni_varejo.png"
    fig.savefig(p4)
    plt.close(fig)
    created.append(p4)

    return created


if __name__ == "__main__":
    files = generate_linkedin_2026_pack()
    for f in files:
        print("Criado:", f)
