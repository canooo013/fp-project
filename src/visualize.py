"""
visualize.py — Visualization Functions
=======================================
All functions here accept processed DataFrames and return
matplotlib Figure objects. They do NOT save files — that
side effect lives in effects.py.

Three required visualizations:
  1. Global CO2 trend over time (line chart)
  2. Top emitters bar chart (latest year)
  3. CO2 per capita vs GDP per capita scatter plot
  4. BONUS: CO2 growth heatmap for major economies
"""

from __future__ import annotations
import matplotlib
matplotlib.use("Agg")   # non-interactive backend (no display needed)
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import numpy as np
from functools import reduce


# ── Colour palette ────────────────────────────────────────────────────────────
PALETTE = {
    "primary":   "#2563EB",
    "secondary": "#DC2626",
    "accent":    "#16A34A",
    "warning":   "#D97706",
    "bg":        "#F8FAFC",
    "grid":      "#E2E8F0",
    "text":      "#1E293B",
}

COUNTRY_COLORS = [
    "#2563EB", "#DC2626", "#16A34A", "#D97706", "#7C3AED",
    "#0891B2", "#BE185D", "#B45309", "#065F46", "#1D4ED8",
    "#991B1B", "#166534", "#92400E", "#5B21B6", "#0E7490",
]


def _base_style(fig, ax, title: str, xlabel: str, ylabel: str) -> None:
    """Apply consistent styling to any chart."""
    fig.patch.set_facecolor(PALETTE["bg"])
    ax.set_facecolor(PALETTE["bg"])
    ax.set_title(title, fontsize=15, fontweight="bold",
                 color=PALETTE["text"], pad=14)
    ax.set_xlabel(xlabel, fontsize=11, color=PALETTE["text"])
    ax.set_ylabel(ylabel, fontsize=11, color=PALETTE["text"])
    ax.tick_params(colors=PALETTE["text"], labelsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(PALETTE["grid"])
    ax.grid(axis="y", color=PALETTE["grid"], linestyle="--", linewidth=0.7)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(
        lambda x, _: f"{x:,.0f}" if x >= 1000 else f"{x:.1f}"
    ))


# ─────────────────────────────────────────────
#  CHART 1 — Global CO2 Trend (Line Chart)
# ─────────────────────────────────────────────

def plot_global_trend(trend_df: pd.DataFrame) -> plt.Figure:
    """
    Pure visualization: global CO2 emissions trend over time.
    Input:  DataFrame with columns [year, global_co2]
    Output: matplotlib Figure
    """
    fig, ax = plt.subplots(figsize=(12, 5))

    ax.fill_between(
        trend_df["year"], trend_df["global_co2"],
        alpha=0.15, color=PALETTE["primary"]
    )
    ax.plot(
        trend_df["year"], trend_df["global_co2"],
        color=PALETTE["primary"], linewidth=2.5, marker="o",
        markersize=3, markevery=5
    )

    # Annotate peak
    peak_idx = trend_df["global_co2"].idxmax()
    peak_row = trend_df.loc[peak_idx]
    ax.annotate(
        f"Peak: {peak_row['global_co2']:,.0f} Mt\n({int(peak_row['year'])})",
        xy=(peak_row["year"], peak_row["global_co2"]),
        xytext=(peak_row["year"] - 6, peak_row["global_co2"] * 0.92),
        fontsize=8.5, color=PALETTE["secondary"],
        arrowprops=dict(arrowstyle="->", color=PALETTE["secondary"], lw=1.2),
    )

    _base_style(fig, ax,
                "Global CO₂ Emissions Trend (1990–2023)",
                "Year", "CO₂ Emissions (Million Tonnes)")
    fig.tight_layout()
    return fig


# ─────────────────────────────────────────────
#  CHART 2 — Top Emitters Bar Chart
# ─────────────────────────────────────────────

def plot_top_emitters(top_df: pd.DataFrame) -> plt.Figure:
    """
    Pure visualization: horizontal bar chart of top CO2 emitters.
    Input:  DataFrame with columns [country, co2, co2_per_capita]
    Output: matplotlib Figure
    """
    df = top_df.sort_values("co2", ascending=True).tail(15)
    colors = [PALETTE["secondary"] if i >= len(df) - 3
              else PALETTE["primary"]
              for i in range(len(df))]

    fig, ax = plt.subplots(figsize=(11, 7))
    bars = ax.barh(df["country"], df["co2"], color=colors,
                   edgecolor="white", linewidth=0.5, height=0.7)

    # Value labels on bars
    for bar, val in zip(bars, df["co2"]):
        ax.text(bar.get_width() + 50, bar.get_y() + bar.get_height() / 2,
                f"{val:,.0f}", va="center", ha="left",
                fontsize=8, color=PALETTE["text"])

    _base_style(fig, ax,
                f"Top CO₂ Emitters — {int(top_df['year'].iloc[0])}",
                "CO₂ Emissions (Million Tonnes)", "Country")
    ax.grid(axis="x", color=PALETTE["grid"], linestyle="--", linewidth=0.7)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    return fig


# ─────────────────────────────────────────────
#  CHART 3 — CO2 per Capita vs GDP per Capita (Scatter)
# ─────────────────────────────────────────────

def plot_co2_vs_gdp(scatter_df: pd.DataFrame) -> plt.Figure:
    """
    Pure visualization: scatter plot of wealth vs emissions intensity.
    Bubble size = total CO2 volume.
    Input:  DataFrame with [country, co2_per_capita, gdp_per_capita, co2]
    Output: matplotlib Figure
    """
    df = scatter_df.dropna(
        subset=["co2_per_capita", "gdp_per_capita"]
    ).copy()

    # Normalize bubble sizes
    max_co2 = df["co2"].max()
    sizes = (df["co2"] / max_co2 * 1200 + 30).clip(30, 1200)

    fig, ax = plt.subplots(figsize=(12, 7))

    scatter = ax.scatter(
        df["gdp_per_capita"] / 1000,   # → thousands USD
        df["co2_per_capita"],
        s=sizes, alpha=0.65,
        c=df["co2_per_capita"],
        cmap="RdYlGn_r",
        edgecolors="white", linewidths=0.5
    )

    # Label notable countries
    notable = {"United States", "China", "India", "Germany",
               "Russia", "Japan", "Saudi Arabia", "Turkey",
               "United Kingdom", "Australia", "Canada", "Brazil"}
    for _, row in df[df["country"].isin(notable)].iterrows():
        ax.annotate(
            row["country"],
            xy=(row["gdp_per_capita"] / 1000, row["co2_per_capita"]),
            fontsize=7.5, color=PALETTE["text"],
            xytext=(4, 4), textcoords="offset points"
        )

    plt.colorbar(scatter, ax=ax, label="CO₂ per Capita (tonnes/person)")
    _base_style(fig, ax,
                "CO₂ per Capita vs GDP per Capita",
                "GDP per Capita (Thousand USD)", "CO₂ per Capita (tonnes/person)")
    ax.set_xscale("log")
    fig.tight_layout()
    return fig


# ─────────────────────────────────────────────
#  CHART 4 — CO2 Over Time: Major Economies (Multi-line)
# ─────────────────────────────────────────────

def plot_major_economies_trend(df: pd.DataFrame) -> plt.Figure:
    """
    Pure visualization: CO2 trend for top economies over time.
    Input:  full cleaned DataFrame
    Output: matplotlib Figure
    """
    countries = [
        "United States", "China", "India", "Germany",
        "United Kingdom", "Japan", "Russia", "Brazil", "Turkey"
    ]
    df_filtered = df[df["country"].isin(countries) & df["co2"].notna()]

    fig, ax = plt.subplots(figsize=(13, 6))

    for i, country in enumerate(countries):
        cdata = df_filtered[df_filtered["country"] == country].sort_values("year")
        if len(cdata) == 0:
            continue
        color = COUNTRY_COLORS[i % len(COUNTRY_COLORS)]
        ax.plot(cdata["year"], cdata["co2"],
                label=country, color=color,
                linewidth=2, marker="o", markersize=2.5)

        # End-of-line label
        last = cdata.iloc[-1]
        ax.annotate(country,
                    xy=(last["year"], last["co2"]),
                    xytext=(3, 0), textcoords="offset points",
                    fontsize=7.5, color=color, va="center")

    _base_style(fig, ax,
                "CO₂ Emissions by Major Economy (1990–2023)",
                "Year", "CO₂ Emissions (Million Tonnes)")
    ax.legend(fontsize=8, loc="upper left", framealpha=0.7,
              ncol=2, frameon=True)
    fig.tight_layout()
    return fig


# ─────────────────────────────────────────────
#  JSON export helpers (pure data extraction)
# ─────────────────────────────────────────────

def build_chart_json(
    trend_df: pd.DataFrame,
    top_df: pd.DataFrame,
    scatter_df: pd.DataFrame,
    stats: dict,
) -> dict:
    """
    Pure function: build the JSON payload for the web front-end.
    Returns a plain dict — no I/O.
    """
    def df_to_records(df: pd.DataFrame) -> list:
        return [
            {k: (None if (isinstance(v, float) and v != v) else v)
             for k, v in row.items()}
            for row in df.to_dict(orient="records")
        ]

    return {
        "stats":         stats,
        "global_trend":  df_to_records(trend_df),
        "top_emitters":  df_to_records(top_df),
        "co2_vs_gdp":    df_to_records(scatter_df.head(60)),
    }
