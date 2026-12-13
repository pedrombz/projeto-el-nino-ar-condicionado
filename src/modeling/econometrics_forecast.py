"""Modelagem Econométrica (Seções 8.4 e 9) e Séries Temporais / Cenários 2027 (Seção 8.5):
- Regressões múltiplas OLS com erros-padrão Newey-West HAC (Demanda e Preços);
- Diagnósticos completos: R², R² ajustado, VIF, Breusch-Godfrey, Breusch-Pagan, Jarque-Bera e estabilidade temporal;
- Teste empírico das 3 hipóteses de Preços × Demanda (Seção 9);
- Decomposição sazonal STL;
- Validação temporal out-of-sample (Naive Sazonal vs SARIMA vs SARIMAX com clima);
- Cenários de previsão para 2027 (separados da base observada, com IC 95%).
"""

from __future__ import annotations

import json
import warnings
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.diagnostic import acorr_breusch_godfrey, het_breuschpagan
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.stattools import jarque_bera
from statsmodels.tsa.seasonal import STL
from statsmodels.tsa.statespace.sarimax import SARIMAX

from src.extraction.config import PROCESSED_DIR, REPORTS_DIR, RESULTS_DIR
from src.analysis.plot_style import PALETTE, add_source_footer, apply_style, format_date_axis
from src.modeling.statistical_analysis import _add_detrended_deseasonalized

FIGURES_DIR = REPORTS_DIR / "figures"


def _fit_ols_hac_with_diagnostics(df: pd.DataFrame, y_col: str, x_cols: list[str], name: str, maxlags: int = 3) -> tuple[object, dict]:
    """Ajusta OLS com erros-padrão Newey-West HAC e calcula todos os diagnósticos exigidos."""
    sub = df[[y_col] + x_cols].dropna().copy()
    y = sub[y_col].astype(float)
    X = sm.add_constant(sub[x_cols].astype(float))

    ols_std = sm.OLS(y, X).fit()
    ols_hac = sm.OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": maxlags})

    # VIF (excluindo constante)
    vif_dict = {}
    X_vals = X.to_numpy()
    for idx, col in enumerate(X.columns):
        if col == "const":
            continue
        vif_dict[col] = round(float(variance_inflation_factor(X_vals, idx)), 3)

    # Testes de resíduos
    bg_lm, bg_p, _, _ = acorr_breusch_godfrey(ols_std, nlags=3, store=False)
    bp_lm, bp_p, _, _ = het_breuschpagan(ols_std.resid, X)
    jb_stat, jb_p, skew, kurt = jarque_bera(ols_std.resid)
    dw = float(sm.stats.stattools.durbin_watson(ols_std.resid))

    coefs = []
    for col in X.columns:
        coefs.append(
            {
                "variavel": col,
                "coef": round(float(ols_hac.params[col]), 5),
                "se_hac": round(float(ols_hac.bse[col]), 5),
                "t_stat": round(float(ols_hac.tvalues[col]), 3),
                "p_value": round(float(ols_hac.pvalues[col]), 5),
                "sig_5pct": bool(ols_hac.pvalues[col] < 0.05),
                "vif": vif_dict.get(col),
            }
        )

    summary = {
        "modelo": name,
        "y": y_col,
        "n": int(len(sub)),
        "r2": round(float(ols_hac.rsquared), 4),
        "r2_adj": round(float(ols_hac.rsquared_adj), 4),
        "aic": round(float(ols_std.aic), 2),
        "bic": round(float(ols_std.bic), 2),
        "f_p_value": round(float(ols_hac.f_pvalue), 6) if ols_hac.f_pvalue is not None else None,
        "diagnosticos": {
            "durbin_watson": round(dw, 3),
            "breusch_godfrey_lag3_p": round(float(bg_p), 5),
            "breusch_pagan_p": round(float(bp_p), 5),
            "jarque_bera_p": round(float(jb_p), 5),
            "max_vif": round(max(vif_dict.values()), 3) if vif_dict else None,
        },
        "coeficientes": coefs,
    }
    return ols_hac, summary


def _eval_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    err = y_true - y_pred
    mae = float(np.mean(np.abs(err)))
    rmse = float(np.sqrt(np.mean(err ** 2)))
    mape = float(np.mean(np.abs(err / np.maximum(y_true, 1e-6))) * 100.0)
    return {"mae": round(mae, 3), "rmse": round(rmse, 3), "mape_pct": round(mape, 2)}


def run_econometrics_and_forecast(data_path: Path | None = None) -> dict:
    apply_style()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(data_path or (PROCESSED_DIR / "base_mensal_consolidada.parquet"))
    df = _add_detrended_deseasonalized(df.sort_values("data").reset_index(drop=True))

    # Variáveis derivadas para econometria
    df["t"] = np.arange(len(df), dtype=float)
    df["log_interesse_ar"] = np.log(df["interesse_ar"].astype(float))
    df["log_renda_ce"] = np.log(df["renda_real_ce"].astype(float))
    df["dummy_covid"] = ((df["data"] >= "2020-03-01") & (df["data"] <= "2020-06-01")).astype(float)
    df["dummy_pandemia_choque_oferta"] = ((df["data"] >= "2020-08-01") & (df["data"] <= "2022-06-01")).astype(float)
    df["busca_residuo_lag1"] = df["interesse_ar_residuo_pct"].shift(1)
    df["anomalia_temp_lag1"] = df["anomalia_temperatura"].shift(1)
    df["cambio_mom_lag1"] = df["cambio_mom_pct"].shift(1)

    # =========================================================================
    # 1. REGRESSÕES MÚLTIPLAS DE DEMANDA (Seção 8.4)
    # =========================================================================
    x_demanda = [
        "anomalia_temperatura",
        "oni",
        "anomalia_precipitacao",
        "mes_sin",
        "mes_cos",
        "t",
        "log_renda_ce",
        "ipca_eletro_rmf_mom",
        "selic_anualizada_pct",
        "dummy_covid",
    ]
    mod_d1, res_d1 = _fit_ols_hac_with_diagnostics(df, "log_interesse_ar", x_demanda, "D1_Demanda_Busca_CE_Log")

    # Teste de estabilidade temporal (Pré-2021 vs Pós-2021)
    _, res_d1_pre = _fit_ols_hac_with_diagnostics(
        df[df["ano"] <= 2020], "log_interesse_ar", x_demanda, "D1_Estabilidade_2015_2020"
    )
    _, res_d1_pos = _fit_ols_hac_with_diagnostics(
        df[df["ano"] >= 2021],
        "log_interesse_ar",
        [c for c in x_demanda if c != "dummy_covid"],
        "D1_Estabilidade_2021_2026",
    )

    # Teste de sensibilidade com INMET A305 pura (n≈98 meses sem imputação climática)
    x_demanda_a305 = ["a305_anomalia_temperatura" if c == "anomalia_temperatura" else c for c in x_demanda]
    _, res_d1_a305 = _fit_ols_hac_with_diagnostics(
        df, "log_interesse_ar", x_demanda_a305, "D1_Sensibilidade_A305_Pura"
    )

    # Modelo D2: PMC Volume Eletrodomésticos Ceará (YoY %)
    x_pmc = [
        "anomalia_temperatura",
        "oni",
        "anomalia_precipitacao",
        "log_renda_ce",
        "selic_anualizada_pct",
        "cambio_yoy_pct",
        "dummy_covid",
    ]
    mod_d2, res_d2 = _fit_ols_hac_with_diagnostics(
        df, "pmc_volume_eletro_ce_yoy_pct", x_pmc, "D2_Demanda_PMC_Eletro_CE_YoY"
    )

    # =========================================================================
    # 2. REGRESSÕES MÚLTIPLAS DE PREÇOS E DEMANDA (Seção 9)
    # =========================================================================
    x_preco_12m_rmf = [
        "interesse_ar_residuo_pct",
        "anomalia_temperatura",
        "cambio_yoy_pct",
        "ipca_geral_rmf_acum12m",
        "selic_anualizada_pct",
        "dummy_pandemia_choque_oferta",
    ]
    mod_p1, res_p1 = _fit_ols_hac_with_diagnostics(
        df[df["ano"] >= 2020], "ipca_ar_rmf_acum12m", x_preco_12m_rmf, "P1_Preco_IPCA_AR_RMF_12m_2020_2026"
    )

    x_preco_12m_br = [
        "interesse_ar_residuo_pct",
        "anomalia_temperatura",
        "cambio_yoy_pct",
        "ipca_geral_br_acum12m",
        "selic_anualizada_pct",
        "dummy_pandemia_choque_oferta",
    ]
    _, res_p2 = _fit_ols_hac_with_diagnostics(
        df, "ipca_ar_br_acum12m", x_preco_12m_br, "P2_Preco_IPCA_AR_Brasil_12m_2015_2026"
    )

    x_preco_mom_rmf = [
        "interesse_ar_residuo_pct",
        "busca_residuo_lag1",
        "anomalia_temperatura",
        "cambio_mom_pct",
        "cambio_mom_lag1",
        "ipca_geral_rmf_mom",
        "mes_sin",
        "mes_cos",
    ]
    _, res_p3 = _fit_ols_hac_with_diagnostics(
        df[df["ano"] >= 2020], "ipca_ar_rmf_mom", x_preco_mom_rmf, "P3_Preco_IPCA_AR_RMF_MoM_2020_2026"
    )

    # --- FIGURA 13: Coeficientes padronizados (t-stats) e Diagnóstico de Resíduos (D1 e P1) ---
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 8.2))

    # Painel A: t-estatísticas HAC do Modelo D1 (Demanda de busca)
    d1_coefs = pd.DataFrame([c for c in res_d1["coeficientes"] if c["variavel"] != "const"])
    d1_coefs = d1_coefs.sort_values("t_stat")
    c_colors = [PALETTE["el_nino"] if p < 0.05 and t > 0 else (PALETTE["la_nina"] if p < 0.05 and t < 0 else PALETTE["muted"])
                for t, p in zip(d1_coefs["t_stat"], d1_coefs["p_value"])]
    axes[0, 0].barh(d1_coefs["variavel"], d1_coefs["t_stat"], color=c_colors, alpha=0.88)
    axes[0, 0].axvline(1.96, color="#333333", ls="--", lw=1.0)
    axes[0, 0].axvline(-1.96, color="#333333", ls="--", lw=1.0)
    axes[0, 0].axvline(0, color="#222222", lw=0.8)
    axes[0, 0].set_title(f"Modelo Demanda D1 — log(Busca CE) | R²={res_d1['r2']:.3f}, R²aj={res_d1['r2_adj']:.3f}", loc="left", fontsize=10.5)
    axes[0, 0].set_xlabel("Estatística t (erros-padrão HAC Newey-West; linhas = ±1,96)")

    # Painel B: Observado vs Ajustado D1
    sub_d1 = df[["data", "log_interesse_ar"] + x_demanda].dropna().copy()
    axes[0, 1].plot(sub_d1["data"], np.exp(sub_d1["log_interesse_ar"]), color=PALETTE["primary"], lw=1.8, label="Observado (Google Trends CE)")
    axes[0, 1].plot(sub_d1["data"], np.exp(mod_d1.fittedvalues), color=PALETTE["el_nino"], lw=1.8, ls="--", label="Ajustado OLS-HAC")
    axes[0, 1].set_title("Ajuste do Modelo de Demanda D1 (2015–2026)", loc="left", fontsize=10.5)
    axes[0, 1].set_ylabel("Índice de busca (0–100)")
    axes[0, 1].legend(loc="upper left", fontsize=8.5)
    format_date_axis(axes[0, 1], 2)

    # Painel C: t-estatísticas HAC do Modelo P1 (Preços IPCA AR RMF 12m)
    p1_coefs = pd.DataFrame([c for c in res_p1["coeficientes"] if c["variavel"] != "const"]).sort_values("t_stat")
    p_colors = [PALETTE["el_nino"] if p < 0.05 and t > 0 else (PALETTE["la_nina"] if p < 0.05 and t < 0 else PALETTE["muted"])
                for t, p in zip(p1_coefs["t_stat"], p1_coefs["p_value"])]
    axes[1, 0].barh(p1_coefs["variavel"], p1_coefs["t_stat"], color=p_colors, alpha=0.88)
    axes[1, 0].axvline(1.96, color="#333333", ls="--", lw=1.0)
    axes[1, 0].axvline(-1.96, color="#333333", ls="--", lw=1.0)
    axes[1, 0].axvline(0, color="#222222", lw=0.8)
    axes[1, 0].set_title(f"Modelo Preços P1 — IPCA AR RMF 12m | R²={res_p1['r2']:.3f}, R²aj={res_p1['r2_adj']:.3f}", loc="left", fontsize=10.5)
    axes[1, 0].set_xlabel("Estatística t (erros-padrão HAC Newey-West; linhas = ±1,96)")

    # Painel D: Resíduos do Modelo D1 ao longo do tempo
    axes[1, 1].plot(sub_d1["data"], mod_d1.resid, color=PALETTE["teal"], lw=1.4)
    axes[1, 1].axhline(0, color="#222222", lw=0.9, ls="--")
    axes[1, 1].set_title(
        f"Resíduos do Modelo D1 (DW={res_d1['diagnosticos']['durbin_watson']:.2f}, Max VIF={res_d1['diagnosticos']['max_vif']:.2f})",
        loc="left",
        fontsize=10.5,
    )
    axes[1, 1].set_ylabel("Resíduo log")
    format_date_axis(axes[1, 1], 2)

    add_source_footer(
        fig,
        "Fonte: Estimações OLS com erros-padrão Newey-West HAC (lag=3) sobre a base mensal consolidada. Barras coloridas indicam significância estatística a 5%.",
    )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "13_modelagem_regressao_coeficientes_residuos.png")
    plt.close(fig)

    # =========================================================================
    # 3. DECOMPOSIÇÃO STL (Seção 8.5)
    # =========================================================================
    ts_gt = pd.Series(df["interesse_ar"].to_numpy(dtype=float), index=df["data"])
    stl = STL(ts_gt, period=12, robust=True).fit()

    fig, axes = plt.subplots(4, 1, figsize=(13, 7.8), sharex=True)
    axes[0].plot(ts_gt.index, ts_gt.values, color=PALETTE["primary"], lw=1.8)
    axes[0].set_ylabel("Observado")
    axes[0].set_title("Decomposição Sazonal STL — Interesse de Busca por Ar-Condicionado no Ceará (2015–2026)", loc="left")

    axes[1].plot(ts_gt.index, stl.trend, color=PALETTE["el_nino"], lw=2.0)
    axes[1].set_ylabel("Tendência")

    axes[2].plot(ts_gt.index, stl.seasonal, color=PALETTE["teal"], lw=1.6)
    axes[2].set_ylabel("Sazonalidade")

    axes[3].bar(ts_gt.index, stl.resid, width=22, color=PALETTE["accent"], alpha=0.8)
    axes[3].axhline(0, color="#222222", lw=0.8)
    axes[3].set_ylabel("Resíduo")
    format_date_axis(axes[3], 1)

    add_source_footer(
        fig,
        "Fonte: Google Trends (BR-CE, 2015-01 a 2026-11). Decomposição STL robusta (período=12) separa tendência estrutural, ciclo sazonal e choques climáticos.",
    )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "14_series_temporais_stl_decomposicao.png")
    plt.close(fig)

    # =========================================================================
    # 4. VALIDAÇÃO OUT-OF-SAMPLE (SARIMA vs SARIMAX(oni_lag2) vs Naive) E CENÁRIOS 2027
    # =========================================================================
    # Usa oni_lag2 (defasagem física de 2 meses confirmada na Seção 8.3: pico r=0,511)
    # Janela de backtest de 12 meses: 2025-11 a 2026-10
    df["oni_lag2"] = df["oni"].shift(2)
    df_ts = df[df["data"] <= "2026-10-01"].dropna(subset=["oni_lag2", "anomalia_temperatura", "interesse_ar"]).copy().set_index("data")
    df_ts.index.freq = "MS"

    y_log_all = np.log(df_ts["interesse_ar"].astype(float))
    exog_all = df_ts[["anomalia_temperatura", "oni_lag2"]].astype(float)

    test_h = 12
    train_y = y_log_all.iloc[:-test_h]
    test_y_real = df_ts["interesse_ar"].iloc[-test_h:].to_numpy(dtype=float)
    train_exog = exog_all.iloc[:-test_h]
    test_exog = exog_all.iloc[-test_h:]

    # Benchmark: Sazonal Naive (y_{t-12})
    pred_naive = df_ts["interesse_ar"].iloc[-2 * test_h : -test_h].to_numpy(dtype=float)
    metrics_naive = _eval_metrics(test_y_real, pred_naive)

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        # SARIMA puro
        m_sarima = SARIMAX(
            train_y, order=(1, 1, 1), seasonal_order=(1, 0, 1, 12), enforce_stationarity=False, enforce_invertibility=False
        ).fit(disp=False)
        pred_sarima = np.exp(m_sarima.get_forecast(steps=test_h).predicted_mean.to_numpy())
        metrics_sarima = _eval_metrics(test_y_real, pred_sarima)

        # SARIMAX com variáveis climáticas (anomalia_temperatura + oni_lag2)
        m_sarimax = SARIMAX(
            train_y,
            exog=train_exog,
            order=(1, 1, 1),
            seasonal_order=(1, 0, 1, 12),
            enforce_stationarity=False,
            enforce_invertibility=False,
        ).fit(disp=False)
        fc_test = m_sarimax.get_forecast(steps=test_h, exog=test_exog)
        pred_sarimax = np.exp(fc_test.predicted_mean.to_numpy())
        metrics_sarimax = _eval_metrics(test_y_real, pred_sarimax)

        # Reajuste final em toda a amostra observada até nov/2026 (oni_lag2 de nov/26 = ONI de set/26 = +2,51!)
        df_ts_full = df.dropna(subset=["oni_lag2", "anomalia_temperatura", "interesse_ar"]).copy().set_index("data")
        df_ts_full.index.freq = "MS"
        m_full = SARIMAX(
            np.log(df_ts_full["interesse_ar"].astype(float)),
            exog=df_ts_full[["anomalia_temperatura", "oni_lag2"]].astype(float),
            order=(1, 1, 1),
            seasonal_order=(1, 0, 1, 12),
            enforce_stationarity=False,
            enforce_invertibility=False,
        ).fit(disp=False)

    future_idx = pd.date_range("2026-12-01", "2027-12-01", freq="MS")
    # Cenário A: Transição para Neutralidade Climática em 2027 (dez/26 ainda sob ONI_lag2=+2,73 observado em out/26)
    exog_neutro = pd.DataFrame(
        {
            "anomalia_temperatura": [0.70] + [0.35, 0.20, 0.10, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            "oni_lag2": [2.73] + [2.4, 2.0, 1.4, 0.8, 0.4, 0.1, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        },
        index=future_idx,
    )
    # Cenário B: El Niño Forte / Persistente ao longo de 2027
    exog_elnino = pd.DataFrame(
        {
            "anomalia_temperatura": [0.90] + [0.75, 0.70, 0.65, 0.60, 0.60, 0.60, 0.60, 0.60, 0.60, 0.65, 0.70, 0.70],
            "oni_lag2": [2.73] + [2.6, 2.4, 2.1, 1.8, 1.6, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5],
        },
        index=future_idx,
    )

    fc_n = m_full.get_forecast(steps=len(future_idx), exog=exog_neutro)
    fc_e = m_full.get_forecast(steps=len(future_idx), exog=exog_elnino)

    ci_n = np.exp(fc_n.conf_int(alpha=0.05))
    ci_e = np.exp(fc_e.conf_int(alpha=0.05))

    df_2027 = pd.DataFrame(
        {
            "data": future_idx,
            "tipo": "previsao_cenario",
            "cenario_neutro_previsto": np.round(np.exp(fc_n.predicted_mean.to_numpy()), 2),
            "cenario_neutro_ic95_inf": np.round(ci_n.iloc[:, 0].to_numpy(), 2),
            "cenario_neutro_ic95_sup": np.round(ci_n.iloc[:, 1].to_numpy(), 2),
            "cenario_el_nino_previsto": np.round(np.exp(fc_e.predicted_mean.to_numpy()), 2),
            "cenario_el_nino_ic95_inf": np.round(ci_e.iloc[:, 0].to_numpy(), 2),
            "cenario_el_nino_ic95_sup": np.round(ci_e.iloc[:, 1].to_numpy(), 2),
        }
    )
    # Mantém apenas os 12 meses de 2027 no arquivo de cenários futuros (sem sobrescrever 2026-11 observado!)
    df_2027_only = df_2027[df_2027["data"].dt.year == 2027].copy().reset_index(drop=True)
    df_2027_only.to_csv(PROCESSED_DIR / "cenarios_previsao_2027.csv", index=False)
    df_2027_only.to_parquet(PROCESSED_DIR / "cenarios_previsao_2027.parquet", index=False)

    # --- FIGURA 15: Validação Out-of-Sample (2025–2026) + Cenários 2027 ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.0), gridspec_kw={"width_ratios": [1.0, 1.25]})

    test_dates = df_ts.index[-test_h:]
    ax1.plot(test_dates, test_y_real, color="#111111", marker="o", lw=2.2, label="Observado (Google Trends CE)")
    ax1.plot(test_dates, pred_naive, color=PALETTE["muted"], ls=":", lw=1.8, label=f"Sazonal Naive (MAPE={metrics_naive['mape_pct']:.1f}%)")
    ax1.plot(test_dates, pred_sarima, color=PALETTE["la_nina"], ls="--", lw=1.9, label=f"SARIMA (MAPE={metrics_sarima['mape_pct']:.1f}%)")
    ax1.plot(test_dates, pred_sarimax, color=PALETTE["el_nino"], marker="s", ms=4, lw=2.1, label=f"SARIMAX + Clima (MAPE={metrics_sarimax['mape_pct']:.1f}%)")
    ax1.set_title("Validação Temporal Out-of-Sample (Nov/2025 – Out/2026)", loc="left")
    ax1.set_ylabel("Índice de busca (0–100)")
    ax1.legend(loc="upper left", fontsize=8.3)
    ax1.tick_params(axis="x", rotation=30)

    # Painel B: Histórico recente (2022–2026) + Cenários 2027 claramente separados
    hist_recent = df[df["ano"] >= 2022]
    ax2.plot(hist_recent["data"], hist_recent["interesse_ar"], color=PALETTE["primary"], lw=2.1, label="Observado (2022–Nov/2026)")
    ax2.axvline(pd.Timestamp("2026-12-01"), color="#333333", ls=":", lw=1.4)
    ax2.text(pd.Timestamp("2026-12-10"), 15, "Horizonte de\nCenários 2027", fontsize=8, color="#333333")

    ax2.plot(df_2027_only["data"], df_2027_only["cenario_neutro_previsto"], color=PALETTE["teal"], lw=2.1, ls="--", label="Cenário 2027: Transição Neutro")
    ax2.fill_between(
        df_2027_only["data"],
        df_2027_only["cenario_neutro_ic95_inf"],
        df_2027_only["cenario_neutro_ic95_sup"],
        color=PALETTE["teal"],
        alpha=0.14,
    )
    ax2.plot(df_2027_only["data"], df_2027_only["cenario_el_nino_previsto"], color=PALETTE["el_nino"], lw=2.2, ls="-.", label="Cenário 2027: El Niño Persistente")
    ax2.fill_between(
        df_2027_only["data"],
        df_2027_only["cenario_el_nino_ic95_inf"],
        df_2027_only["cenario_el_nino_ic95_sup"],
        color=PALETTE["el_nino"],
        alpha=0.14,
    )
    ax2.set_title("Cenários Condicionais SARIMAX para 2027 (Não são Dados Observados)", loc="left")
    ax2.set_ylabel("Índice de busca projetado (escala relativa)")
    ax2.legend(loc="upper left", fontsize=8.3)
    format_date_axis(ax2, 1)

    add_source_footer(
        fig,
        "Fonte: Modelo SARIMAX(1,1,1)(1,0,1,12) ajustado em log(interesse_ar) com anomalia térmica e ONI. Faixas = IC 95%. Projeções 2027 são cenários condicionais.",
    )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "15_previsao_sarimax_validacao_e_cenarios_2027.png")
    plt.close(fig)

    output = {
        "regressoes_demanda": {
            "D1_principal": res_d1,
            "D1_sensibilidade_a305_pura": res_d1_a305,
            "D1_estabilidade_2015_2020": res_d1_pre,
            "D1_estabilidade_2021_2026": res_d1_pos,
            "D2_pmc_eletro_ce_yoy": res_d2,
        },
        "regressoes_precos": {
            "P1_ipca_ar_rmf_12m": res_p1,
            "P2_ipca_ar_br_12m": res_p2,
            "P3_ipca_ar_rmf_mom": res_p3,
        },
        "series_temporais_backtest_12m": {
            "periodo_teste": f"{test_dates[0].strftime('%Y-%m')} a {test_dates[-1].strftime('%Y-%m')}",
            "sazonal_naive": metrics_naive,
            "sarima": metrics_sarima,
            "sarimax_clima": metrics_sarimax,
        },
        "cenarios_2027_resumo": {
            "media_cenario_neutro": round(float(df_2027_only["cenario_neutro_previsto"].mean()), 2),
            "media_cenario_el_nino": round(float(df_2027_only["cenario_el_nino_previsto"].mean()), 2),
            "diferenca_el_nino_vs_neutro_pct": round(
                float(
                    (df_2027_only["cenario_el_nino_previsto"].mean() / df_2027_only["cenario_neutro_previsto"].mean() - 1.0)
                    * 100.0
                ),
                2,
            ),
            "pico_mes_2027": df_2027_only.loc[df_2027_only["cenario_el_nino_previsto"].idxmax(), "data"].strftime("%Y-%m"),
        },
    }
    (RESULTS_DIR / "phase4_modeling_results.json").write_text(
        json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return output


if __name__ == "__main__":
    res = run_econometrics_and_forecast()
    print("=== Demanda D1 ===", res["regressoes_demanda"]["D1_principal"]["r2"], res["regressoes_demanda"]["D1_principal"]["r2_adj"])
    for c in res["regressoes_demanda"]["D1_principal"]["coeficientes"]:
        print(" ", c)
    print("\n=== Preços P1 (RMF 12m) ===", res["regressoes_precos"]["P1_ipca_ar_rmf_12m"]["r2"], res["regressoes_precos"]["P1_ipca_ar_rmf_12m"]["r2_adj"])
    for c in res["regressoes_precos"]["P1_ipca_ar_rmf_12m"]["coeficientes"]:
        print(" ", c)
    print("\n=== Backtest 12m ===", json.dumps(res["series_temporais_backtest_12m"], indent=2))
    print("\n=== Cenários 2027 ===", json.dumps(res["cenarios_2027_resumo"], indent=2))
