"""Análise Estatística Formal (Fase 4 — Seções 8.1, 8.2 e 8.3):
- Correlações de Pearson e Spearman (nível e dessazonalizado/sem tendência), com p-valores e n;
- Comparação rigorosa entre fases ENSO (média, mediana, DP, IC 95% via bootstrap em bloco,
  Kruskal-Wallis, Mann-Whitney U e regressão com efeitos fixos mensais + erros HAC Newey-West);
- Análise de defasagem temporal (lags 0, 1, 2 e 3 meses) entre clima/ONI, demanda e preços.
"""

from __future__ import annotations

import json
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats
import statsmodels.api as sm

from src.extraction.config import PROCESSED_DIR, REPORTS_DIR, RESULTS_DIR
from src.analysis.plot_style import ENSO_COLORS, PALETTE, add_source_footer, apply_style

FIGURES_DIR = REPORTS_DIR / "figures"


def _add_detrended_deseasonalized(df: pd.DataFrame) -> pd.DataFrame:
    """Remove tendência linear e sazonalidade mensal (mês civil) das séries de interesse
    para evitar correlações espúrias entre variáveis com ciclo anual ou crescimento secular.
    """
    out = df.copy()
    t = np.arange(len(out), dtype=float)

    # 1) Interesse de busca (Ceará): log(y) ~ t + dummies de mês -> resíduo * 100 ≈ desvio %
    y_log = np.log(out["interesse_ar"].astype(float))
    X = pd.get_dummies(out["mes"], prefix="m", drop_first=True, dtype=float)
    X["t"] = t
    X = sm.add_constant(X)
    fit = sm.OLS(y_log, X).fit()
    out["interesse_ar_residuo_pct"] = fit.resid * 100.0

    # 2) Anomalia térmica da A305 pura (para teste de sensibilidade)
    ref_a305 = out[out["ano"] <= 2024].groupby("mes")["a305_temp_media"].transform("mean")
    ref_map = out[out["ano"] <= 2024].groupby("mes")["a305_temp_media"].mean()
    out["a305_anomalia_temperatura"] = out["a305_temp_media"] - out["mes"].map(ref_map)

    # 3) Precipitação dessazonalizada (anomalia em mm)
    prec_map = out[out["ano"] <= 2024].groupby("mes")["precipitacao"].mean()
    out["anomalia_precipitacao"] = out["precipitacao"] - out["mes"].map(prec_map)

    return out


def _corr_pair(df: pd.DataFrame, x_col: str, y_col: str, label: str, regime: str) -> dict:
    sub = df[[x_col, y_col]].dropna()
    n = int(len(sub))
    if n < 6:
        return {"par": label, "regime": regime, "n": n, "pearson_r": None, "pearson_p": None, "spearman_rho": None, "spearman_p": None}
    pr, pp = stats.pearsonr(sub[x_col], sub[y_col])
    sr, sp = stats.spearmanr(sub[x_col], sub[y_col])
    return {
        "par": label,
        "x": x_col,
        "y": y_col,
        "regime": regime,
        "n": n,
        "pearson_r": round(float(pr), 4),
        "pearson_p": round(float(pp), 5),
        "spearman_rho": round(float(sr), 4),
        "spearman_p": round(float(sp), 5),
        "sig_5pct": bool(pp < 0.05 or sp < 0.05),
    }


def _block_bootstrap_ci(values: np.ndarray, block_size: int = 3, n_boot: int = 2000, seed: int = 42) -> tuple[float, float]:
    """Intervalo de confiança 95% via bootstrap em bloco (preserva dependência temporal curta)."""
    rng = np.random.default_rng(seed)
    n = len(values)
    if n < 4:
        return (np.nan, np.nan)
    n_blocks = int(np.ceil(n / block_size))
    means = np.empty(n_boot, dtype=float)
    for b in range(n_boot):
        starts = rng.integers(0, max(1, n - block_size + 1), size=n_blocks)
        sample = np.concatenate([values[s : s + block_size] for s in starts])[:n]
        means[b] = np.mean(sample)
    return (round(float(np.percentile(means, 2.5)), 4), round(float(np.percentile(means, 97.5)), 4))


def _compare_enso_variable(df: pd.DataFrame, col: str, label: str, include_month_fe: bool = True) -> dict:
    sub = df[["data", "mes", "fase_enso", col]].dropna().copy()
    groups = {}
    for phase in ["El Niño", "Neutro", "La Niña"]:
        vals = sub.loc[sub["fase_enso"] == phase, col].to_numpy(dtype=float)
        ci_low, ci_high = _block_bootstrap_ci(vals)
        groups[phase] = {
            "n": int(len(vals)),
            "media": round(float(np.mean(vals)), 4),
            "mediana": round(float(np.median(vals)), 4),
            "dp": round(float(np.std(vals, ddof=1)), 4) if len(vals) > 1 else np.nan,
            "ic95_boot_inf": ci_low,
            "ic95_boot_sup": ci_high,
        }

    # Kruskal-Wallis e Mann-Whitney U (El Niño vs La Niña; El Niño vs Neutro)
    g_en = sub.loc[sub["fase_enso"] == "El Niño", col]
    g_ln = sub.loc[sub["fase_enso"] == "La Niña", col]
    g_nt = sub.loc[sub["fase_enso"] == "Neutro", col]
    kw_stat, kw_p = stats.kruskal(g_en, g_nt, g_ln)
    mw_en_ln_stat, mw_en_ln_p = stats.mannwhitneyu(g_en, g_ln, alternative="two-sided")
    mw_en_nt_stat, mw_en_nt_p = stats.mannwhitneyu(g_en, g_nt, alternative="two-sided")

    # Regressão com dummies ENSO (referência = Neutro) + efeitos fixos de mês + Newey-West HAC (lags=3)
    X = pd.DataFrame(index=sub.index)
    X["el_nino"] = (sub["fase_enso"] == "El Niño").astype(float)
    X["la_nina"] = (sub["fase_enso"] == "La Niña").astype(float)
    if include_month_fe:
        m_dum = pd.get_dummies(sub["mes"], prefix="m", drop_first=True, dtype=float)
        X = pd.concat([X, m_dum], axis=1)
    X = sm.add_constant(X)
    ols_hac = sm.OLS(sub[col].astype(float), X).fit(cov_type="HAC", cov_kwds={"maxlags": 3})

    diff_en_ln = groups["El Niño"]["media"] - groups["La Niña"]["media"]
    diff_en_nt = groups["El Niño"]["media"] - groups["Neutro"]["media"]
    var_pct_en_vs_nt = (
        round((diff_en_nt / abs(groups["Neutro"]["media"])) * 100.0, 2)
        if abs(groups["Neutro"]["media"]) > 1e-3
        else None
    )

    return {
        "variavel": col,
        "descricao": label,
        "n_total": int(len(sub)),
        "grupos": groups,
        "diferenca_el_nino_vs_la_nina": round(float(diff_en_ln), 4),
        "diferenca_el_nino_vs_neutro": round(float(diff_en_nt), 4),
        "variacao_pct_el_nino_vs_neutro": var_pct_en_vs_nt,
        "kruskal_wallis_H": round(float(kw_stat), 4),
        "kruskal_wallis_p": round(float(kw_p), 5),
        "mann_whitney_en_vs_ln_p": round(float(mw_en_ln_p), 5),
        "mann_whitney_en_vs_nt_p": round(float(mw_en_nt_p), 5),
        "hac_ols_el_nino_vs_neutro": {
            "coef": round(float(ols_hac.params["el_nino"]), 4),
            "se_hac": round(float(ols_hac.bse["el_nino"]), 4),
            "p_value": round(float(ols_hac.pvalues["el_nino"]), 5),
        },
        "hac_ols_la_nina_vs_neutro": {
            "coef": round(float(ols_hac.params["la_nina"]), 4),
            "se_hac": round(float(ols_hac.bse["la_nina"]), 4),
            "p_value": round(float(ols_hac.pvalues["la_nina"]), 5),
        },
    }


def run_statistical_analysis(data_path: Path | None = None) -> dict:
    apply_style()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(data_path or (PROCESSED_DIR / "base_mensal_consolidada.parquet"))
    df = _add_detrended_deseasonalized(df.sort_values("data").reset_index(drop=True))

    # --- 8.1. Correlações (Pearson e Spearman) ---
    corr_specs = [
        ("temp_media", "interesse_ar", "Temperatura média × Interesse busca (nível)", "Nivel"),
        ("anomalia_temperatura", "interesse_ar_residuo_pct", "Anomalia térmica × Busca dessazonalizada/sem tendência", "Dessazonalizado"),
        ("a305_anomalia_temperatura", "interesse_ar_residuo_pct", "[Sensibilidade A305 pura] Anomalia A305 × Busca dessaz.", "Sensibilidade"),
        ("temp_media", "volume_varejo", "Temperatura média × Volume PMC Eletrodomésticos CE", "Nivel"),
        ("anomalia_temperatura", "pmc_volume_eletro_ce_yoy_pct", "Anomalia térmica × PMC Eletrodomésticos CE (YoY %)", "Dessazonalizado"),
        ("oni", "temp_media", "ONI × Temperatura média Fortaleza (nível)", "Nivel"),
        ("oni", "anomalia_temperatura", "ONI × Anomalia térmica Fortaleza", "Dessazonalizado"),
        ("oni", "a305_anomalia_temperatura", "[Sensibilidade A305 pura] ONI × Anomalia A305", "Sensibilidade"),
        ("oni", "interesse_ar", "ONI × Interesse busca Ceará (nível)", "Nivel"),
        ("oni", "interesse_ar_residuo_pct", "ONI × Busca dessazonalizada/sem tendência", "Dessazonalizado"),
        ("interesse_ar", "ipca_ar_rmf_mom", "Interesse busca × IPCA Ar-condicionado RMF (mensal %)", "Nivel"),
        ("interesse_ar_residuo_pct", "ipca_ar_rmf_mom", "Busca dessaz. × IPCA Ar-condicionado RMF (mensal %)", "Dessazonalizado"),
        ("interesse_ar", "ipca_ar_rmf_acum12m", "Interesse busca × IPCA Ar-condicionado RMF (acum. 12m)", "Nivel"),
        ("pmc_volume_eletro_ce_yoy_pct", "ipca_ar_rmf_acum12m", "PMC Eletrodomésticos CE (YoY) × IPCA Ar-condicionado RMF (12m)", "Dessazonalizado"),
        ("precipitacao", "interesse_ar", "Precipitação mensal × Interesse busca (nível)", "Nivel"),
        ("anomalia_precipitacao", "interesse_ar_residuo_pct", "Anomalia precipitação × Busca dessaz./sem tendência", "Dessazonalizado"),
        ("precipitacao", "volume_varejo", "Precipitação mensal × Volume PMC Eletrodomésticos CE", "Nivel"),
        ("cambio_yoy_pct", "ipca_ar_rmf_acum12m", "Câmbio USD/BRL (YoY %) × IPCA Ar-condicionado RMF (12m)", "Controle_Custos"),
        ("cambio_yoy_pct", "ipca_ar_br_acum12m", "Câmbio USD/BRL (YoY %) × IPCA Ar-condicionado Brasil (12m)", "Controle_Custos"),
    ]
    corr_rows = [_corr_pair(df, x, y, lbl, reg) for x, y, lbl, reg in corr_specs]
    df_corr = pd.DataFrame(corr_rows)
    df_corr.to_csv(RESULTS_DIR / "stat_correlacoes.csv", index=False)

    # --- 8.2. Comparação entre fases ENSO ---
    enso_comparisons = [
        _compare_enso_variable(df, "anomalia_temperatura", "Anomalia térmica Fortaleza (°C)"),
        _compare_enso_variable(df, "a305_anomalia_temperatura", "Anomalia térmica A305 pura (°C — sensibilidade)"),
        _compare_enso_variable(df, "dias_calor", "Dias quentes no mês (T_máx ≥ 32 °C)"),
        _compare_enso_variable(df, "interesse_ar_residuo_pct", "Interesse busca CE dessazonalizado/sem tendência (%)"),
        _compare_enso_variable(df, "pmc_volume_eletro_ce_yoy_pct", "PMC Volume Eletrodomésticos CE — YoY (%)"),
        _compare_enso_variable(df[df["ano"] >= 2020], "ipca_ar_rmf_mom", "IPCA Ar-condicionado RM Fortaleza — MoM (%, 2020–2026)"),
        _compare_enso_variable(df, "ipca_ar_br_mom", "IPCA Ar-condicionado Brasil — MoM (%, 2015–2026)"),
    ]

    # --- 8.3. Análise de Defasagem Temporal (lags 0, 1, 2, 3 meses) ---
    lag_specs = [
        ("oni", "anomalia_temperatura", "ONI(t-k) → Anomalia térmica Fortaleza(t)"),
        ("anomalia_temperatura", "interesse_ar_residuo_pct", "Anomalia térmica(t-k) → Busca dessazonalizada CE(t)"),
        ("temp_media", "interesse_ar", "Temp. média(t-k) → Interesse busca CE nível(t)"),
        ("oni", "interesse_ar_residuo_pct", "ONI(t-k) → Busca dessazonalizada CE(t)"),
        ("anomalia_temperatura", "pmc_volume_eletro_ce_yoy_pct", "Anomalia térmica(t-k) → PMC Eletrodomésticos CE YoY(t)"),
        ("interesse_ar_residuo_pct", "ipca_ar_rmf_mom", "Busca dessaz.(t-k) → IPCA Ar-condicionado RMF MoM(t)"),
        ("cambio_yoy_pct", "ipca_ar_rmf_acum12m", "Câmbio YoY(t-k) → IPCA Ar-condicionado RMF 12m(t)"),
    ]
    lag_rows = []
    for x_col, y_col, label in lag_specs:
        for k in [0, 1, 2, 3]:
            shifted = pd.DataFrame({"x": df[x_col].shift(k), "y": df[y_col]}).dropna()
            pr, pp = stats.pearsonr(shifted["x"], shifted["y"])
            sr, sp = stats.spearmanr(shifted["x"], shifted["y"])
            lag_rows.append(
                {
                    "relacao": label,
                    "x": x_col,
                    "y": y_col,
                    "lag_meses": k,
                    "n": int(len(shifted)),
                    "pearson_r": round(float(pr), 4),
                    "pearson_p": round(float(pp), 5),
                    "spearman_rho": round(float(sr), 4),
                    "spearman_p": round(float(sp), 5),
                }
            )
    df_lags = pd.DataFrame(lag_rows)
    df_lags.to_csv(RESULTS_DIR / "stat_defasagens.csv", index=False)

    # --- FIGURA 11: Matriz de correlações Spearman + Defasagens temporais (lags 0..3) ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.2), gridspec_kw={"width_ratios": [1.15, 1.0]})

    mat_cols = {
        "oni": "ONI",
        "anomalia_temperatura": "Anom. Temp.",
        "anomalia_precipitacao": "Anom. Precip.",
        "interesse_ar_residuo_pct": "Busca AR (dessaz.)",
        "pmc_volume_eletro_ce_yoy_pct": "PMC Eletro YoY",
        "ipca_ar_rmf_mom": "IPCA AR RMF MoM",
        "cambio_yoy_pct": "Câmbio YoY",
    }
    corr_mat = df[list(mat_cols.keys())].rename(columns=mat_cols).corr(method="spearman")
    mask = np.triu(np.ones_like(corr_mat, dtype=bool), k=1)
    sns.heatmap(
        corr_mat,
        mask=mask,
        annot=True,
        fmt=".2f",
        cmap="RdBu_r",
        vmin=-0.8,
        vmax=0.8,
        center=0,
        linewidths=0.6,
        cbar_kws={"shrink": 0.8},
        ax=ax1,
    )
    ax1.set_title("Matriz de Correlação de Spearman (Variáveis Dessazonalizadas)", loc="left")

    key_lags = [
        "ONI(t-k) → Anomalia térmica Fortaleza(t)",
        "Anomalia térmica(t-k) → Busca dessazonalizada CE(t)",
        "ONI(t-k) → Busca dessazonalizada CE(t)",
        "Anomalia térmica(t-k) → PMC Eletrodomésticos CE YoY(t)",
        "Câmbio YoY(t-k) → IPCA Ar-condicionado RMF 12m(t)",
    ]
    colors_l = [PALETTE["el_nino"], PALETTE["primary"], PALETTE["accent"], PALETTE["teal"], PALETTE["purple"]]
    for lbl, col_c in zip(key_lags, colors_l):
        sub_l = df_lags[df_lags["relacao"] == lbl]
        short_lbl = lbl.split("→")[0].replace("(t-k)", "") + "→ " + lbl.split("→")[1].replace("(t)", "").strip()
        ax2.plot(sub_l["lag_meses"], sub_l["pearson_r"], marker="o", lw=2.1, color=col_c, label=short_lbl)
    ax2.axhline(0, color="#222222", lw=0.9, ls="--")
    ax2.set_xticks([0, 1, 2, 3])
    ax2.set_xticklabels(["Lag 0\n(mesmo mês)", "Lag 1\n(1 mês antes)", "Lag 2\n(2 meses antes)", "Lag 3\n(3 meses antes)"])
    ax2.set_ylabel("Correlação de Pearson (r)")
    ax2.set_title("Análise de Defasagem Temporal (Clima/Câmbio → Mercado)", loc="left")
    ax2.legend(loc="best", fontsize=7.8)

    add_source_footer(
        fig,
        "Fonte: Base mensal consolidada (2015–2026). Variáveis dessazonalizadas/sem tendência reduzem correlações espúrias de ciclo anual; correlação não implica causalidade.",
    )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "11_estatistica_correlacoes_defasagens.png")
    plt.close(fig)

    # --- FIGURA 12: Comparação entre Fases ENSO com IC 95% (Bootstrap em Bloco) ---
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.6))
    panels = [
        ("anomalia_temperatura", "Anomalia Térmica\nFortaleza (°C)"),
        ("interesse_ar_residuo_pct", "Busca AR Ceará\n(Dessaz./Sem Tend., %)"),
        ("ipca_ar_rmf_mom", "IPCA AR RM Fortaleza\n(Variação Mensal %, 2020+)"),
    ]
    comp_by_var = {c["variavel"]: c for c in enso_comparisons}
    order = ["La Niña", "Neutro", "El Niño"]

    for ax, (var, title) in zip(axes, panels):
        info = comp_by_var[var]
        means = [info["grupos"][p]["media"] for p in order]
        lows = [info["grupos"][p]["media"] - info["grupos"][p]["ic95_boot_inf"] for p in order]
        highs = [info["grupos"][p]["ic95_boot_sup"] - info["grupos"][p]["media"] for p in order]
        x = np.arange(len(order))
        ax.bar(x, means, color=[ENSO_COLORS[p] for p in order], alpha=0.8, width=0.55)
        ax.errorbar(x, means, yerr=[lows, highs], fmt="none", ecolor="#222222", capsize=5, lw=1.6)
        ax.axhline(0, color="#222222", lw=0.9, ls="--")
        ax.set_xticks(x)
        ax.set_xticklabels(order)
        ax.set_title(title, loc="left", fontsize=11)
        kw_p = info["kruskal_wallis_p"]
        hac_p = info["hac_ols_el_nino_vs_neutro"]["p_value"]
        ax.text(
            0.04,
            0.92,
            f"Kruskal-Wallis p={kw_p:.4f}\nHAC (EN vs Neutro) p={hac_p:.4f}",
            transform=ax.transAxes,
            va="top",
            fontsize=8,
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="#CCCCCC"),
        )

    add_source_footer(
        fig,
        "Fonte: Base mensal consolidada (2015–2026). Barras = médias por fase oficial NOAA; hastes = IC 95% (bootstrap em bloco de 3 meses); p-valores HAC controlam mês civil e autocorrelação.",
    )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "12_estatistica_comparacao_enso_ic95.png")
    plt.close(fig)

    output = {
        "correlacoes": corr_rows,
        "comparacoes_enso": enso_comparisons,
        "defasagens": lag_rows,
    }
    (RESULTS_DIR / "phase4_statistical_tests.json").write_text(
        json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return output


if __name__ == "__main__":
    res = run_statistical_analysis()
    print("=== Top Correlações ===")
    for r in res["correlacoes"]:
        print(f"  {r['par']:62s} | r={r['pearson_r']:+.3f} (p={r['pearson_p']:.4f}) | rho={r['spearman_rho']:+.3f} | n={r['n']}")
    print("\n=== Comparações ENSO ===")
    for c in res["comparacoes_enso"]:
        print(f"  {c['descricao']:52s} | EN={c['grupos']['El Niño']['media']:+.3f}, NT={c['grupos']['Neutro']['media']:+.3f}, LN={c['grupos']['La Niña']['media']:+.3f} | KW p={c['kruskal_wallis_p']:.4f} | HAC EN p={c['hac_ols_el_nino_vs_neutro']['p_value']:.4f}")
