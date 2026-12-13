"""Dashboard Executivo — Impacto do El Niño no mercado de ar-condicionado em Fortaleza (2015–2027).

Execução local:
    streamlit run dashboard/app.py
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
RESULTS_DIR = PROJECT_ROOT / "reports" / "results"

ENSO_COLORS = {
    "El Niño": "#D64541",
    "La Niña": "#2E86AB",
    "Neutro": "#7F8C8D",
}
MESES_PT = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]

st.set_page_config(
    page_title="El Niño e Ar-Condicionado em Fortaleza (2015–2027)",
    page_icon=":material/thermostat:",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data
def load_datasets() -> dict:
    df = pd.read_parquet(PROCESSED_DIR / "base_mensal_consolidada.parquet").sort_values("data").reset_index(drop=True)
    df_2027 = pd.read_parquet(PROCESSED_DIR / "cenarios_previsao_2027.parquet").sort_values("data").reset_index(drop=True)
    stat_tests = json.loads((RESULTS_DIR / "phase4_statistical_tests.json").read_text(encoding="utf-8"))
    modeling = json.loads((RESULTS_DIR / "phase4_modeling_results.json").read_text(encoding="utf-8"))
    df_corr = pd.read_csv(RESULTS_DIR / "stat_correlacoes.csv")
    df_lags = pd.read_csv(RESULTS_DIR / "stat_defasagens.csv")
    df_inv = pd.read_csv(RESULTS_DIR / "phase1_inventory.csv")
    return {
        "df": df,
        "df_2027": df_2027,
        "stat_tests": stat_tests,
        "modeling": modeling,
        "df_corr": df_corr,
        "df_lags": df_lags,
        "df_inv": df_inv,
    }


def add_enso_bands(fig: go.Figure, df: pd.DataFrame, row: int | None = None, col: int | None = None) -> None:
    """Adiciona faixas verticais sombreadas para episódios oficiais de El Niño e La Niña."""
    sub = df[["data", "fase_enso"]].dropna().sort_values("data").reset_index(drop=True)
    i, n = 0, len(sub)
    while i < n:
        phase = sub.loc[i, "fase_enso"]
        if phase in ("El Niño", "La Niña"):
            j = i
            while j < n and sub.loc[j, "fase_enso"] == phase:
                j += 1
            x0 = sub.loc[i, "data"]
            x1 = sub.loc[j - 1, "data"] + pd.offsets.MonthEnd(1)
            kwargs = dict(x0=x0, x1=x1, fillcolor=ENSO_COLORS[phase], opacity=0.13, layer="below", line_width=0)
            if row is not None and col is not None:
                fig.add_vrect(**kwargs, row=row, col=col)
            else:
                fig.add_vrect(**kwargs)
            i = j
        else:
            i += 1


def style_plotly(fig: go.Figure, height: int = 420, is_subplots: bool = False) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=20, r=20, t=80 if is_subplots else 55, b=30),
        legend=dict(orientation="h", yanchor="bottom", y=1.07 if is_subplots else 1.02, xanchor="left", x=0),
        hovermode="x unified",
    )
    return fig


# --- Carregamento de dados reais validados ---
data_bundle = load_datasets()
df_full: pd.DataFrame = data_bundle["df"]
df_2027: pd.DataFrame = data_bundle["df_2027"]
stat_tests: dict = data_bundle["stat_tests"]
modeling: dict = data_bundle["modeling"]
df_corr: pd.DataFrame = data_bundle["df_corr"]
df_lags: pd.DataFrame = data_bundle["df_lags"]

# --- Barra lateral: navegação e filtros globais ---
with st.sidebar:
    st.markdown("### :material/thermostat: Clima & Mercado — Fortaleza")
    st.caption("Dados reais observados: jan/2015 a nov/2026 (143 meses fechados). Cenários 2027 exibidos separadamente.")

    page = st.radio(
        "Navegação das seções",
        [
            "Visão geral",
            "Clima",
            "Demanda",
            "Preços",
            "Análise estatística",
            "Inteligência de Mercado",
        ],
        key="nav_page",
    )

    st.divider()
    st.markdown("**Filtros globais**")
    ano_min, ano_max = st.slider(
        "Período de análise (anos)",
        min_value=int(df_full["ano"].min()),
        max_value=int(df_full["ano"].max()),
        value=(2015, 2026),
        key="filter_years",
    )

    fases_sel = st.pills(
        "Fases oficiais ENSO (NOAA ONI)",
        options=["El Niño", "Neutro", "La Niña"],
        default=["El Niño", "Neutro", "La Niña"],
        selection_mode="multi",
        key="filter_enso",
    )
    incluir_sem_oni = st.checkbox(
        "Incluir nov/2026 (ONI OND ainda não divulgado)",
        value=True,
        key="filter_no_oni",
    )

    st.divider()
    st.caption(
        "Fontes: INMET A305, ECMWF ERA5, NASA POWER, NOAA CPC, IBGE (PMC 8883, IPCA 1419/7060, PNAD 5439), "
        "Google Trends (BR-CE), IPEADATA e Eletros/Suframa."
    )

# Aplicação dos filtros globais (sem alterar a base original)
mask_year = df_full["ano"].between(ano_min, ano_max)
if fases_sel:
    mask_enso = df_full["fase_enso"].isin(fases_sel)
    if incluir_sem_oni:
        mask_enso = mask_enso | df_full["fase_enso"].isna()
else:
    mask_enso = pd.Series(True, index=df_full.index)

df = df_full[mask_year & mask_enso].copy().reset_index(drop=True)

# Cabeçalho executivo
st.title("Impacto do El Niño no mercado de ar-condicionado em Fortaleza", anchor=False)
st.caption(
    f"Recorte ativo: {ano_min}–{ano_max} | Fases ENSO: {', '.join(fases_sel) if fases_sel else 'Todas'} "
    f"| Meses exibidos: {len(df)} (dados reais observados; projeções 2027 sinalizadas à parte)."
)

if df.empty:
    st.warning("Nenhum registro corresponde à combinação de filtros selecionada. Ajuste o período ou as fases ENSO.", title="Sem registros no recorte")
    st.stop()

# =============================================================================
# PÁGINA 1 — VISÃO GERAL
# =============================================================================
if page == "Visão geral":
    temp_med = df["temp_media"].mean()
    anom_med = df["anomalia_temperatura"].mean()
    busca_med = df["interesse_ar"].mean()
    pmc_yoy = df["pmc_volume_eletro_ce_yoy_pct"].dropna().mean()
    ipca_ar_12m_last = df["ipca_ar_rmf_acum12m"].dropna()
    ipca_ar_val = ipca_ar_12m_last.iloc[-1] if not ipca_ar_12m_last.empty else np.nan
    ipca_ar_period = df.loc[ipca_ar_12m_last.index[-1], "data"].strftime("%m/%Y") if not ipca_ar_12m_last.empty else "indisponível"

    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        st.metric(
            "Temp. média (Fortaleza)",
            f"{temp_med:.2f} °C",
            f"{anom_med:+.2f} °C vs ref.",
            border=True,
            help="Média mensal de Fortaleza (INMET A305 + ERA5 calibrado sazonalmente nas lacunas).",
        )
    with k2:
        st.metric(
            "Anomalia máxima",
            f"{df['anomalia_temperatura'].max():+.2f} °C",
            df.loc[df["anomalia_temperatura"].idxmax(), "data"].strftime("%b/%Y"),
            border=True,
            help="Maior desvio positivo mensal frente à referência climatológica 2015–2024.",
        )
    with k3:
        st.metric(
            "Busca AR (Ceará)",
            f"{busca_med:.1f} / 100",
            f"Pico: {int(df['interesse_ar'].max())} ({df.loc[df['interesse_ar'].idxmax(), 'data'].strftime('%b/%Y')})",
            border=True,
            help="Google Trends BR-CE para 'ar condicionado' (índice relativo de pesquisa, não representa vendas efetivas).",
        )
    with k4:
        st.metric(
            "PMC Eletro CE (YoY)",
            f"{pmc_yoy:+.1f}%" if pd.notna(pmc_yoy) else "N/D",
            "Média anual",
            border=True,
            help="IBGE PMC Tabela 8883 — Volume de vendas de Eletrodomésticos no Ceará (proxy estadual setorial).",
        )
    with k5:
        st.metric(
            "IPCA AR RMF (12m)",
            f"{ipca_ar_val:+.2f}%" if pd.notna(ipca_ar_val) else "Indisp. (<2020)",
            f"Ref.: {ipca_ar_period}" if pd.notna(ipca_ar_val) else "Inicia jan/2020",
            border=True,
            help="IBGE IPCA Tabela 7060 — Subitem 3201002.Ar-condicionado na RM Fortaleza.",
        )

    with st.container(border=True):
        st.subheader("Temperatura de Fortaleza × interesse de pesquisa no Ceará sob episódios ENSO", anchor=False)
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        add_enso_bands(fig, df)
        fig.add_trace(
            go.Scatter(
                x=df["data"], y=df["temp_media"], name="Temperatura média Fortaleza (°C)",
                line=dict(color="#D64541", width=2.2),
            ),
            secondary_y=False,
        )
        fig.add_trace(
            go.Scatter(
                x=df["data"], y=df["interesse_ar"], name="Busca 'ar condicionado' CE (0–100)",
                line=dict(color="#1B365D", width=2.2),
            ),
            secondary_y=True,
        )
        fig.update_yaxes(title_text="Temperatura média (°C)", secondary_y=False)
        fig.update_yaxes(title_text="Índice Google Trends (0–100)", secondary_y=True)
        style_plotly(fig, height=430)
        st.plotly_chart(
            fig,
            width="stretch",
            alt="Temperatura média mensal em Fortaleza e interesse de busca por ar-condicionado no Ceará com faixas de El Niño e La Niña, mostrando picos coincidentes em 2023-2024 e nov/2026.",
        )

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown("**Síntese das evidências quantitativas**")
            st.markdown(
                """
                - **Clima → Demanda de busca (confirmada):** Cada `+1,0 °C` de anomalia térmica em Fortaleza associa-se a **`+13,7%`** no interesse de pesquisa no Ceará (`p = 0,00002`, modelo OLS-HAC `R² = 0,894`), robusto mesmo usando apenas dados puros da estação INMET A305 (`+16,1%`, `p = 0,0004`).
                - **Indicador antecedente (`ONI`):** Enquanto o calor local impacta a procura no mesmo mês (`lag 0`, `r = +0,470`), o índice **ONI da NOAA antecede a demanda em 2 meses (`lag 2`, `r = +0,511`, `p < 0,0001`)**.
                - **Preços vs inflação geral (hipótese refutada no acumulado):** Entre `2020-01` e `2026-11`, o IPCA Ar-condicionado na RM Fortaleza acumulou **`+31,3%`**, abaixo do IPCA Geral (`+48,4%`; **`-11,6%` em termos reais**).
                """
            )
    with c2:
        with st.container(border=True):
            st.markdown("**Transparência sobre proxies e lacunas**")
            st.markdown(
                """
                - **Vendas unitárias em Fortaleza:** Inexistentes em fonte pública aberta; triangulamos busca específica (`Google Trends BR-CE`), varejo estadual de eletrodomésticos (`PMC IBGE CE`) e oferta nacional (`Eletros/Suframa ZFM`).
                - **Preços nominais por BTU/tecnologia:** Indisponíveis em série histórica aberta (`2015–2026`); usamos `IPCA 3201002.Ar-condicionado` (`RM Fortaleza 2020+`; `Brasil 2015+`) para preços e `Google Trends` comparativo para demanda por BTU/tecnologia.
                - **Estação INMET A305:** Inoperante a partir de mai/2024 e ausente em `2026.zip`; lacunas cobertas por reanálise ERA5/NASA POWER calibrada (`r = 0,964`, `RMSE = 0,169 °C`).
                """
            )

# =============================================================================
# PÁGINA 2 — CLIMA
# =============================================================================
elif page == "Clima":
    col1, col2 = st.columns([1.4, 1.0])
    with col1:
        with st.container(border=True):
            st.subheader("Temperatura média, máxima e mínima mensal — Fortaleza", anchor=False)
            fig = go.Figure()
            add_enso_bands(fig, df)
            fig.add_trace(go.Scatter(x=df["data"], y=df["temp_max"], name="Máxima média (°C)", line=dict(color="#E67E22", width=1.8)))
            fig.add_trace(go.Scatter(x=df["data"], y=df["temp_media"], name="Média mensal (°C)", line=dict(color="#1B365D", width=2.3)))
            fig.add_trace(go.Scatter(x=df["data"], y=df["temp_min"], name="Mínima média (°C)", line=dict(color="#2E86AB", width=1.6)))
            fig.update_yaxes(title_text="Temperatura (°C)")
            style_plotly(fig, height=400)
            st.plotly_chart(
                fig,
                width="stretch",
                alt="Evolução das temperaturas média, máxima e mínima mensais de Fortaleza entre 2015 e 2026 sob episódios de El Niño e La Niña.",
            )
    with col2:
        with st.container(border=True):
            st.subheader("Anomalia térmica por fase ENSO", anchor=False)
            df_e = df.dropna(subset=["fase_enso"])
            fig_box = px.box(
                df_e,
                x="fase_enso",
                y="anomalia_temperatura",
                color="fase_enso",
                color_discrete_map=ENSO_COLORS,
                category_orders={"fase_enso": ["La Niña", "Neutro", "El Niño"]},
                points="all",
                labels={"fase_enso": "Fase ENSO (NOAA)", "anomalia_temperatura": "Anomalia térmica (°C)"},
            )
            fig_box.add_hline(y=0, line_dash="dash", line_color="#333333")
            fig_box.update_layout(showlegend=False)
            style_plotly(fig_box, height=400)
            st.plotly_chart(
                fig_box,
                width="stretch",
                alt="Distribuição das anomalias térmicas mensais em Fortaleza por fase ENSO, com mediana mais alta em El Niño (+0,08 °C) e mais baixa em La Niña (-0,13 °C).",
            )

    col3, col4 = st.columns(2)
    with col3:
        with st.container(border=True):
            st.subheader("Anomalias térmicas mensais (°C vs ref. 2015–2024)", anchor=False)
            colors_bar = ["#D64541" if v >= 0 else "#2E86AB" for v in df["anomalia_temperatura"]]
            fig_an = go.Figure(go.Bar(x=df["data"], y=df["anomalia_temperatura"], marker_color=colors_bar, name="Anomalia (°C)"))
            fig_an.add_hline(y=0, line_color="#222222", line_width=1)
            fig_an.update_yaxes(title_text="Anomalia (°C)")
            style_plotly(fig_an, height=360)
            st.plotly_chart(
                fig_an,
                width="stretch",
                alt="Anomalias térmicas mensais em Fortaleza destacando picos extremos em mar/2016, jan/2024 e nov/2026.",
            )
    with col4:
        with st.container(border=True):
            st.subheader("Precipitação acumulada (mm) e dias quentes (≥ 32 °C)", anchor=False)
            fig_pr = make_subplots(specs=[[{"secondary_y": True}]])
            fig_pr.add_trace(go.Bar(x=df["data"], y=df["precipitacao"], name="Precipitação (mm)", marker_color="#2E86AB", opacity=0.45), secondary_y=False)
            fig_pr.add_trace(go.Scatter(x=df["data"], y=df["dias_calor"], name="Dias com T_máx ≥ 32 °C", line=dict(color="#D64541", width=2.0)), secondary_y=True)
            fig_pr.update_yaxes(title_text="Precipitação (mm)", secondary_y=False)
            fig_pr.update_yaxes(title_text="Dias quentes no mês", secondary_y=True)
            style_plotly(fig_pr, height=360)
            st.plotly_chart(
                fig_pr,
                width="stretch",
                alt="Relação inversa entre precipitação mensal na quadra chuvosa e quantidade de dias quentes acima de 32 graus em Fortaleza.",
            )

    with st.expander("Rastreabilidade da fonte climática (INMET A305 vs reanálise calibrada)", expanded=False):
        src_counts = df["fonte_clima"].value_counts().rename_axis("Fonte climática").reset_index(name="Meses no recorte")
        st.dataframe(src_counts, hide_index=True, width="stretch", alt="Contagem de meses por origem climática no recorte filtrado.")

# =============================================================================
# PÁGINA 3 — DEMANDA
# =============================================================================
elif page == "Demanda":
    with st.container(border=True):
        st.subheader("Interesse de busca (Ceará vs Brasil) e vendas de eletrodomésticos (IBGE PMC Ceará)", anchor=False)
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.10, subplot_titles=("Google Trends: 'ar condicionado' (índice relativo 0–100)", "IBGE PMC Tabela 8883: Eletrodomésticos Ceará (2022 = 100)"))
        add_enso_bands(fig, df, row=1, col=1)
        add_enso_bands(fig, df, row=2, col=1)
        fig.add_trace(go.Scatter(x=df["data"], y=df["interesse_ar"], name="Busca Ceará (BR-CE)", line=dict(color="#1B365D", width=2.3)), row=1, col=1)
        fig.add_trace(go.Scatter(x=df["data"], y=df["interesse_ar_br"], name="Busca Brasil (BR)", line=dict(color="#16A085", width=1.6, dash="dash")), row=1, col=1)
        fig.add_trace(go.Scatter(x=df["data"], y=df["pmc_volume_eletro_ce_idx"], name="PMC Volume Eletro CE", line=dict(color="#E67E22", width=2.0)), row=2, col=1)
        fig.add_trace(go.Scatter(x=df["data"], y=df["pmc_receita_eletro_ce_idx"], name="PMC Receita Nominal Eletro CE", line=dict(color="#7D3C98", width=1.6, dash="dot")), row=2, col=1)
        style_plotly(fig, height=560, is_subplots=True)
        st.plotly_chart(
            fig,
            width="stretch",
            alt="Séries mensais do interesse de pesquisa por ar-condicionado no Ceará e Brasil e índices de volume e receita de eletrodomésticos no Ceará.",
        )

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.subheader("Sazonalidade mensal: calor × busca × varejo", anchor=False)
            saz = df.groupby("mes", as_index=False).agg(
                busca=("interesse_ar", "mean"),
                pmc=("pmc_volume_eletro_ce_idx", "mean"),
                tmax=("temp_max", "mean"),
            )
            saz["mes_nome"] = saz["mes"].apply(lambda m: MESES_PT[int(m) - 1])
            fig_s = make_subplots(specs=[[{"secondary_y": True}]])
            fig_s.add_trace(go.Bar(x=saz["mes_nome"], y=saz["busca"], name="Busca AR Ceará (0–100)", marker_color="#1B365D", opacity=0.75), secondary_y=False)
            fig_s.add_trace(go.Scatter(x=saz["mes_nome"], y=saz["tmax"], name="Temp. máxima Fortaleza (°C)", line=dict(color="#D64541", width=2.4), mode="lines+markers"), secondary_y=True)
            fig_s.update_yaxes(title_text="Busca média (0–100)", secondary_y=False)
            fig_s.update_yaxes(title_text="Temp. máxima média (°C)", secondary_y=True)
            style_plotly(fig_s, height=370)
            st.plotly_chart(
                fig_s,
                width="stretch",
                alt="Ciclo sazonal médio mostrando pico de buscas em novembro e menor procura em julho, acompanhando a temperatura máxima de Fortaleza.",
            )
    with c2:
        with st.container(border=True):
            st.subheader("Comparativo de buscas por tecnologia e BTUs (mesma escala CE)", anchor=False)
            dim = st.segmented_control(
                "Dimensão comparativa (Google Trends BR-CE)",
                ["Capacidade (BTUs)", "Tecnologia (Inverter vs Convencional)"],
                default="Capacidade (BTUs)",
                key="demand_dim",
            )
            fig_cmp = go.Figure()
            if dim == "Capacidade (BTUs)":
                fig_cmp.add_trace(go.Scatter(x=df["data"], y=df["comp_btu_9000_ce"].rolling(3).mean(), name="9.000 BTUs (MM3)", line=dict(color="#2E86AB", width=2.2)))
                fig_cmp.add_trace(go.Scatter(x=df["data"], y=df["comp_btu_12000_ce"].rolling(3).mean(), name="12.000 BTUs (MM3)", line=dict(color="#1B365D", width=2.4)))
                fig_cmp.add_trace(go.Scatter(x=df["data"], y=df["comp_btu_18000_ce"].rolling(3).mean(), name="18.000 BTUs (MM3)", line=dict(color="#E67E22", width=2.0, dash="dash")))
            else:
                fig_cmp.add_trace(go.Scatter(x=df["data"], y=df["comp_tec_inverter_ce"].rolling(3).mean(), name="Inverter (MM3)", line=dict(color="#16A085", width=2.5)))
                fig_cmp.add_trace(go.Scatter(x=df["data"], y=df["comp_tec_convencional_ce"].rolling(3).mean(), name="Convencional (MM3)", line=dict(color="#7F8C8D", width=2.0, dash="dash")))
            fig_cmp.update_yaxes(title_text="Índice relativo conjunto (0–100)")
            style_plotly(fig_cmp, height=325)
            st.plotly_chart(
                fig_cmp,
                width="stretch",
                alt="Evolução comparativa da busca no Ceará: modelos inverter representam 97,3% das buscas de tecnologia e 9.000/12.000 BTUs concentram 90,9% das buscas de capacidade.",
            )

    df_z = df.dropna(subset=["zfm_split_producao"])
    if not df_z.empty:
        with st.container(border=True):
            st.subheader("Contexto industrial nacional — produção e saída ZFM (AC Split, Eletros/Suframa)", anchor=False)
            st.caption("Atenção: indicadores estritamente nacionais (Zona Franca de Manaus, NCM 8415.10.11, 2022–06/2026); não representam vendas locais de Fortaleza.")
            fig_z = go.Figure()
            fig_z.add_trace(go.Bar(x=df_z["data"], y=df_z["zfm_split_producao"] / 1000.0, name="Produção ZFM (mil un.)", marker_color="#1B365D", opacity=0.75))
            fig_z.add_trace(go.Scatter(x=df_z["data"], y=df_z["zfm_split_saida"] / 1000.0, name="Saída ZFM (mil un.)", line=dict(color="#E67E22", width=2.3), mode="lines+markers"))
            fig_z.update_yaxes(title_text="Milhares de unidades / mês")
            style_plotly(fig_z, height=340)
            st.plotly_chart(
                fig_z,
                width="stretch",
                alt="Produção e saída mensal de ar-condicionado Split na Zona Franca de Manaus mostrando boom em 2024-2025 e contração de estoques no primeiro semestre de 2026.",
            )

# =============================================================================
# PÁGINA 4 — PREÇOS
# =============================================================================
elif page == "Preços":
    st.info(
        "Não existe base pública aberta com preços nominais históricos (R$) de ar-condicionado por marca/BTU/tecnologia em Fortaleza para 2015–2026. "
        "A análise de preços baseia-se no **IPCA oficial do IBGE** — incluindo o subitem específico **`3201002.Ar-condicionado`** na RM Fortaleza (`2020-01` a `2026-11`) e no Brasil (`2015-01` a `2026-11`).",
        title="Nota metodológica sobre fontes de preços",
        icon=":material/info:",
    )

    df20 = df[df["ano"] >= 2020].copy()
    if not df20.empty:
        with st.container(border=True):
            st.subheader("RM Fortaleza (2020–2026): inflação acumulada de ar-condicionado vs inflação geral e substitutos", anchor=False)
            fig_p = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.11, row_heights=[0.6, 0.4], subplot_titles=("Índices acumulados (Jan/2020 = 100)", "Preço real relativo: Ar-condicionado / IPCA Geral RMF (Jan/2020 = 100)"))
            add_enso_bands(fig_p, df20, row=1, col=1)
            add_enso_bands(fig_p, df20, row=2, col=1)
            fig_p.add_trace(go.Scatter(x=df20["data"], y=df20["ipca_geral_rmf_idx2020"], name="IPCA Geral RMF", line=dict(color="#222222", width=2.3)), row=1, col=1)
            fig_p.add_trace(go.Scatter(x=df20["data"], y=df20["ipca_ar_rmf_idx2020"], name="IPCA Ar-condicionado RMF", line=dict(color="#D64541", width=2.5)), row=1, col=1)
            fig_p.add_trace(go.Scatter(x=df20["data"], y=df20["ipca_eletro_rmf_idx2020"], name="IPCA Eletrodomésticos RMF", line=dict(color="#1B365D", width=1.8, dash="dash")), row=1, col=1)
            fig_p.add_trace(go.Scatter(x=df20["data"], y=df20["ipca_ventilador_rmf_idx2020"], name="IPCA Ventilador RMF", line=dict(color="#16A085", width=1.6, dash="dot")), row=1, col=1)
            fig_p.add_trace(go.Scatter(x=df20["data"], y=df20["ipca_ar_rmf_real_rel_geral_idx2020"], name="Preço real relativo AR / Geral", line=dict(color="#7D3C98", width=2.3)), row=2, col=1)
            fig_p.add_hline(y=100, line_dash="dash", line_color="#444444", row=2, col=1)
            style_plotly(fig_p, height=560, is_subplots=True)
            st.plotly_chart(
                fig_p,
                width="stretch",
                alt="Inflação acumulada na RM Fortaleza mostrando ar-condicionado (+31,3%) abaixo do IPCA geral (+48,4%), com repique real temporário no El Niño 2023-2024 seguido de queda real em 2025-2026.",
            )
    else:
        st.warning("O subitem específico IPCA Ar-condicionado na RM Fortaleza inicia em janeiro/2020. Amplie o filtro de anos para visualizar a série local.", title="Recorte anterior a 2020")

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.subheader("Série longa (2015–2026): IPCA Ar-condicionado Brasil × câmbio USD/BRL", anchor=False)
            fig_fx = make_subplots(specs=[[{"secondary_y": True}]])
            fig_fx.add_trace(go.Scatter(x=df["data"], y=df["ipca_ar_br_idx2015"], name="IPCA Ar-condicionado Brasil (2015=100)", line=dict(color="#D64541", width=2.2)), secondary_y=False)
            fig_fx.add_trace(go.Scatter(x=df["data"], y=df["ipca_geral_br_idx2015"], name="IPCA Geral Brasil (2015=100)", line=dict(color="#222222", width=1.8, dash="dash")), secondary_y=False)
            fig_fx.add_trace(go.Scatter(x=df["data"], y=df["cambio_usd_brl"], name="Câmbio USD/BRL (R$)", line=dict(color="#E67E22", width=1.9)), secondary_y=True)
            fig_fx.update_yaxes(title_text="Índice (Jan/2015 = 100)", secondary_y=False)
            fig_fx.update_yaxes(title_text="R$ / US$", secondary_y=True)
            style_plotly(fig_fx, height=370)
            st.plotly_chart(
                fig_fx,
                width="stretch",
                alt="Evolução de longo prazo do IPCA Ar-condicionado Brasil frente ao IPCA Geral e taxa de câmbio USD/BRL entre 2015 e 2026.",
            )
    with c2:
        with st.container(border=True):
            st.subheader("Sazonalidade mensal dos preços de ar-condicionado", anchor=False)
            saz_p = df.groupby("mes", as_index=False).agg(
                rmf=("ipca_ar_rmf_mom", "mean"),
                br=("ipca_ar_br_mom", "mean"),
            )
            saz_p["mes_nome"] = saz_p["mes"].apply(lambda m: MESES_PT[int(m) - 1])
            fig_sp = go.Figure()
            if saz_p["rmf"].notna().any():
                fig_sp.add_trace(go.Bar(x=saz_p["mes_nome"], y=saz_p["rmf"], name="RM Fortaleza (2020–2026, % a.m.)", marker_color="#D64541", opacity=0.8))
            fig_sp.add_trace(go.Scatter(x=saz_p["mes_nome"], y=saz_p["br"], name="Brasil (2015–2026, % a.m.)", line=dict(color="#1B365D", width=2.2), mode="lines+markers"))
            fig_sp.add_hline(y=0, line_color="#222222", line_width=1)
            fig_sp.update_yaxes(title_text="Variação mensal média (%)")
            style_plotly(fig_sp, height=370)
            st.plotly_chart(
                fig_sp,
                width="stretch",
                alt="Variação mensal média de preços de ar-condicionado destacando pico de reajustes em outubro e quedas médias entre março e junho.",
            )

# =============================================================================
# PÁGINA 5 — ANÁLISE ESTATÍSTICA E MODELAGEM
# =============================================================================
elif page == "Análise estatística":
    st.caption("Resultados completos calculados sobre a amostra integral validada (`2015-01` a `2026-11`), com erros-padrão HAC Newey-West e testes de sensibilidade.")

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.subheader("Matriz de correlação de Spearman (variáveis dessazonalizadas)", anchor=False)
            mat_cols = {
                "oni": "ONI",
                "anomalia_temperatura": "Anom. Temp.",
                "precipitacao": "Precipitação",
                "interesse_ar": "Busca AR CE",
                "pmc_volume_eletro_ce_yoy_pct": "PMC Eletro YoY",
                "ipca_ar_rmf_mom": "IPCA AR MoM",
                "cambio_yoy_pct": "Câmbio YoY",
            }
            cmat = df[list(mat_cols.keys())].rename(columns=mat_cols).corr(method="spearman").round(2)
            fig_hm = px.imshow(
                cmat,
                text_auto=True,
                color_continuous_scale="RdBu_r",
                zmin=-0.8,
                zmax=0.8,
                aspect="auto",
            )
            style_plotly(fig_hm, height=390)
            st.plotly_chart(
                fig_hm,
                width="stretch",
                alt="Matriz de correlação de Spearman entre variáveis climáticas, ENSO, busca por ar-condicionado, vendas estaduais, IPCA e câmbio.",
            )
    with c2:
        with st.container(border=True):
            st.subheader("Defasagem temporal (lags 0 a 3 meses): ONI antecede a procura", anchor=False)
            key_rels = [
                "ONI(t-k) → Anomalia térmica Fortaleza(t)",
                "Anomalia térmica(t-k) → Busca dessazonalizada CE(t)",
                "ONI(t-k) → Busca dessazonalizada CE(t)",
                "Câmbio YoY(t-k) → IPCA Ar-condicionado RMF 12m(t)",
            ]
            sub_lags = df_lags[df_lags["relacao"].isin(key_rels)].copy()
            fig_lag = px.line(
                sub_lags,
                x="lag_meses",
                y="pearson_r",
                color="relacao",
                markers=True,
                labels={"lag_meses": "Defasagem (meses antes)", "pearson_r": "Correlação de Pearson (r)", "relacao": "Relação"},
            )
            fig_lag.add_hline(y=0, line_dash="dash", line_color="#333333")
            fig_lag.update_xaxes(tickvals=[0, 1, 2, 3])
            style_plotly(fig_lag, height=390)
            st.plotly_chart(
                fig_lag,
                width="stretch",
                alt="Correlações defasadas mostrando que a temperatura local atua em lag 0 (r=0,47), enquanto o ONI atinge pico em lag 2 (r=0,51) e o câmbio em lag 3 (r=0,41).",
            )

    with st.container(border=True):
        st.subheader("Modelos econométricos OLS-HAC (demanda e preços)", anchor=False)
        mod_choice = st.segmented_control(
            "Selecione o modelo econométrico",
            [
                "D1: Demanda Busca CE (Principal)",
                "D1-Sensibilidade: INMET A305 Pura",
                "D2: PMC Eletrodomésticos CE YoY",
                "P1: Preços IPCA AR RMF (12m)",
                "P3: Preços IPCA AR RMF (MoM)",
            ],
            default="D1: Demanda Busca CE (Principal)",
            key="model_selector",
        )
        mod_map = {
            "D1: Demanda Busca CE (Principal)": modeling["regressoes_demanda"]["D1_principal"],
            "D1-Sensibilidade: INMET A305 Pura": modeling["regressoes_demanda"]["D1_sensibilidade_a305_pura"],
            "D2: PMC Eletrodomésticos CE YoY": modeling["regressoes_demanda"]["D2_pmc_eletro_ce_yoy"],
            "P1: Preços IPCA AR RMF (12m)": modeling["regressoes_precos"]["P1_ipca_ar_rmf_12m"],
            "P3: Preços IPCA AR RMF (MoM)": modeling["regressoes_precos"]["P3_ipca_ar_rmf_mom"],
        }
        m_info = mod_map[mod_choice]
        with st.container(horizontal=True):
            st.metric("Amostra (n)", str(m_info["n"]), border=True)
            st.metric("R²", f"{m_info['r2']:.4f}", border=True)
            st.metric("R² ajustado", f"{m_info['r2_adj']:.4f}", border=True)
            st.metric("Max VIF", f"{m_info['diagnosticos']['max_vif']:.2f}", border=True)
            st.metric("Durbin-Watson", f"{m_info['diagnosticos']['durbin_watson']:.2f}", border=True)

        df_coef = pd.DataFrame(m_info["coeficientes"])
        st.dataframe(
            df_coef,
            hide_index=True,
            width="stretch",
            alt="Tabela de coeficientes estimados, erros-padrão HAC Newey-West, estatísticas t, valores-p e VIF do modelo selecionado.",
        )

    with st.container(border=True):
        st.subheader("Cenários condicionais SARIMAX para 2027 (projeções, não dados observados)", anchor=False)
        bt = modeling["series_temporais_backtest_12m"]
        st.caption(
            f"Backtest out-of-sample ({bt['periodo_teste']}): Sazonal Naive MAPE = {bt['sazonal_naive']['mape_pct']:.2f}% | "
            f"SARIMA MAPE = {bt['sarima']['mape_pct']:.2f}% | SARIMAX (anomalia + ONI lag 2) MAPE = {bt['sarimax_clima']['mape_pct']:.2f}%."
        )
        hist22 = df_full[df_full["ano"] >= 2022]
        fig_fc = go.Figure()
        fig_fc.add_trace(go.Scatter(x=hist22["data"], y=hist22["interesse_ar"], name="Observado (2022–Nov/2026)", line=dict(color="#1B365D", width=2.3)))
        fig_fc.add_trace(go.Scatter(x=df_2027["data"], y=df_2027["cenario_neutro_previsto"], name="Cenário 2027: Transição Neutro", line=dict(color="#16A085", width=2.2, dash="dash")))
        fig_fc.add_trace(go.Scatter(x=df_2027["data"], y=df_2027["cenario_el_nino_previsto"], name="Cenário 2027: El Niño Persistente", line=dict(color="#D64541", width=2.3, dash="dashdot")))
        fig_fc.add_vline(x=pd.Timestamp("2026-12-01"), line_dash="dot", line_color="#444444")
        fig_fc.update_yaxes(title_text="Índice relativo de busca (escala Google Trends)")
        style_plotly(fig_fc, height=380)
        st.plotly_chart(
            fig_fc,
            width="stretch",
            alt="Histórico observado até nov/2026 separado dos dois cenários condicionais SARIMAX para 2027, com demanda média 21,2% maior em El Niño persistente.",
        )

    with st.expander("Tabela completa de correlações (Pearson e Spearman) e comparações ENSO", expanded=False):
        st.dataframe(df_corr, hide_index=True, width="stretch", alt="Tabela completa de correlações de Pearson e Spearman com valores-p e tamanhos de amostra.")

# =============================================================================
# PÁGINA 6 — INTELIGÊNCIA DE MERCADO
# =============================================================================
else:
    st.subheader("Principais descobertas executivas (respostas às 16 perguntas de negócio)", anchor=False)
    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown("**1. Clima e demanda em Fortaleza/Ceará**")
            st.markdown(
                """
                - **Aquecimento local:** Fortaleza registrou média de `27,35 °C` (`2015–2026`), tendência de `+0,20 °C/década` e os 3 maiores picos de anomalia exatamente em grandes episódios de El Niño (`jan/2024: +1,18 °C`, `mar/2016: +1,08 °C`, `nov/2026: +1,02 °C`).
                - **Elasticidade climática comprovada:** Controlando tendência, sazonalidade, renda e Selic, `+1 °C` de anomalia térmica eleva a busca por ar-condicionado em **`+13,7%`** (`p = 0,00002`); períodos de **El Niño** operam **`+14,5 p.p.`** acima de **La Niña** na busca dessazonalizada (`Kruskal-Wallis p < 0,0001`).
                - **Janelas de pico comercial:** A procura atinge o topo em **outubro–janeiro** (pico em **novembro** na busca e **dezembro** na PMC Eletrodomésticos) e o vale em **junho–julho** (busca) / **fevereiro** (PMC).
                - **Perfil do consumidor (busca CE `2020–2026`):** **`Inverter` domina `97,3%`** das buscas comparativas; **`9.000 BTUs` (`50,5%`)** e **`12.000 BTUs` (`40,4%`)** concentram **`90,9%`** do interesse de capacidade.
                """
            )
    with c2:
        with st.container(border=True):
            st.markdown("**2. Preços, oferta e dinâmica competitiva**")
            st.markdown(
                """
                - **Sem inflação real estrutural:** Entre `2020-01` e `2026-11`, o `IPCA Ar-condicionado RM Fortaleza` subiu **`+31,3%`** contra **`+48,4%`** do IPCA Geral (**`-11,6%` reais**).
                - **Três regimes distintos de preços × demanda (Seção 9):**
                  1. `2020–2022` (La Niña + pandemia): preços dispararam por **choque cambial/custos** (`câmbio lag 3: r = +0,410, p = 0,0003`) mesmo sem pico climático.
                  2. `2023–2024` (El Niño forte): **demanda e preços subiram juntos** (`+6,5%` reais acima do IPCA Geral na RMF).
                  3. `2025–2026` (pós-boom ZFM): demanda atingiu recorde (`nov/2026 = 100`), mas **excesso de oferta/estoques** (`12,2 mi` de splits produzidos na ZFM em 2024–2025) manteve os preços nominais em queda.
                - **Sazonalidade de preços:** Maiores reajustes médios em **outubro** (pré-Black Friday / pré-calor extremo); maiores descontos médios em **maio–junho**.
                """
            )

    with st.container(border=True):
        st.subheader("Plano acionável para o varejo de climatização em Fortaleza", anchor=False)
        plan_df = pd.DataFrame(
            [
                {
                    "Frente": "Gatilho antecipado de compras (Lead time ZFM)",
                    "Indicador monitorado": "NOAA ONI ≥ +0,5 °C por 2–3 trimestres consecutivos (lag 2 meses, r = +0,511)",
                    "Ação recomendada": "Antecipar pedidos de 9.000 e 12.000 BTUs Inverter em 60–90 dias antes do pico térmico de out–jan, evitando ruptura e frete emergencial.",
                },
                {
                    "Frente": "Gestão de estoque e capital de giro",
                    "Indicador monitorado": "Produção/Saída ZFM (Eletros/Suframa) + taxa Selic (β = -1,3%/p.p.)",
                    "Ação recomendada": "Evitar sobre-estocagem pós-El Niño (como ocorrido no 1S/2026, quando a indústria recuou 39% por excesso de estoque) ajustando giro conforme juros e oferta nacional.",
                },
                {
                    "Frente": "Precificação dinâmica e margem",
                    "Indicador monitorado": "Câmbio USD/BRL (defasagem 3 meses, r = +0,410) + sazonalidade IPCA (pico out, vale mai)",
                    "Ação recomendada": "Proteger margem antes do repasse cambial de 90 dias; concentrar promoções de giro em mai–jun (quadra chuvosa) e preservar margem em out–jan.",
                },
                {
                    "Frente": "Mix de portfólio e campanhas",
                    "Indicador monitorado": "Share de busca Ceará: Inverter (97,3%), 9k BTUs (50,5%), 12k BTUs (40,4%)",
                    "Ação recomendada": "Focar mídia paga e combos com instalação (pico paralelo em nov–jan) em splits Inverter 9k/12k BTUs; posicionar 18k BTUs para nicho comercial/salas amplas.",
                },
            ]
        )
        st.dataframe(plan_df, hide_index=True, width="stretch", alt="Matriz de recomendações comerciais para estoque, compras, precificação e campanhas no varejo de Fortaleza.")

    with st.container(border=True):
        st.subheader("Limitações formais do estudo", anchor=False)
        st.markdown(
            """
            1. **Ausência de vendas unitárias municipais de ar-condicionado:** `Google Trends` mede intenção relativa estadual (`BR-CE`) e a `PMC-IBGE` mede o varejo estadual agregado de eletrodomésticos (`CE`).
            2. **Ausência de série histórica pública de preços nominais (R$) por SKU/BTU/tecnologia:** Impede comparar *preços* históricos entre inverter vs convencional ou entre 9k/12k/18k BTUs; essas perguntas foram respondidas na dimensão de demanda de busca.
            3. **Quebra da cesta do IPCA RM Fortaleza em 2020:** O subitem `3201002.Ar-condicionado` só possui medição local oficial a partir de `jan/2020` (ausente em `2015–2019`).
            4. **Inoperância da estação INMET A305 em 2024–2026:** Mitigada com calibração sazonal ERA5/NASA POWER (`r = 0,964`) e validada por análise de sensibilidade na A305 pura (`n = 99`).
            5. **Correlação não implica causalidade definitiva:** Os modelos econométricos controlam sazonalidade, tendência, renda, câmbio, Selic e COVID-19, mas choques não observados de estoque varejista e campanhas de marcas podem influenciar preços e vendas de curto prazo.
            """
        )
