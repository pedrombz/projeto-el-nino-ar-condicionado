"""Configuração visual padronizada para gráficos executivos de portfólio."""

from __future__ import annotations

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import seaborn as sns

PALETTE = {
    "el_nino": "#D64541",      # Vermelho coral (aquecimento)
    "la_nina": "#2E86AB",      # Azul oceânico (resfriamento)
    "neutro": "#7F8C8D",       # Cinza neutro
    "primary": "#1B365D",      # Azul marinho executivo
    "accent": "#E67E22",       # Laranja quente
    "teal": "#16A085",         # Verde-azulado
    "purple": "#7D3C98",       # Roxo para séries auxiliares
    "muted": "#95A5A6",
    "grid": "#E5E8EC",
}

ENSO_COLORS = {
    "El Niño": PALETTE["el_nino"],
    "La Niña": PALETTE["la_nina"],
    "Neutro": PALETTE["neutro"],
}

MESES_PT = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]


def apply_style() -> None:
    """Aplica estilo limpo e consistente em todas as figuras Matplotlib/Seaborn."""
    sns.set_theme(style="whitegrid")
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#CCCCCC",
            "axes.grid": True,
            "grid.color": PALETTE["grid"],
            "grid.linestyle": "--",
            "grid.linewidth": 0.7,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "font.family": "sans-serif",
            "font.sans-serif": ["DejaVu Sans", "Arial", "Segoe UI"],
            "axes.titlesize": 12.5,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "legend.fontsize": 9,
            "legend.frameon": True,
            "legend.facecolor": "white",
            "legend.edgecolor": "#E0E0E0",
            "figure.dpi": 150,
            "savefig.dpi": 200,
            "savefig.bbox": "tight",
        }
    )


def shade_enso_episodes(ax: plt.Axes, df: pd.DataFrame, alpha: float = 0.14) -> None:
    """Sombreia episódios oficiais de El Niño (vermelho) e La Niña (azul) no eixo temporal."""
    sub = df[["data", "fase_enso"]].dropna().sort_values("data").reset_index(drop=True)
    if sub.empty:
        return

    added_labels: set[str] = set()
    i = 0
    n = len(sub)
    while i < n:
        phase = sub.loc[i, "fase_enso"]
        if phase in ("El Niño", "La Niña"):
            j = i
            while j < n and sub.loc[j, "fase_enso"] == phase:
                j += 1
            start = sub.loc[i, "data"]
            end = sub.loc[j - 1, "data"] + pd.offsets.MonthEnd(1)
            label = f"Episódio {phase} (NOAA ONI)" if phase not in added_labels else None
            added_labels.add(phase)
            ax.axvspan(start, end, color=ENSO_COLORS[phase], alpha=alpha, lw=0, label=label)
            i = j
        else:
            i += 1


def format_date_axis(ax: plt.Axes, interval_years: int = 1) -> None:
    ax.xaxis.set_major_locator(mdates.YearLocator(interval_years))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))


def add_source_footer(fig: plt.Figure, text: str) -> None:
    fig.text(
        0.01,
        -0.015,
        text,
        ha="left",
        va="top",
        fontsize=8,
        color="#555555",
        style="italic",
    )
