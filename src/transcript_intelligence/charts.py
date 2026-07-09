"""Matplotlib figures for the report and dashboard.

Palette and rules follow the data-viz method: fixed hue per entity (never cycled),
one y-axis per panel (time trends use stacked small multiples, never a dual axis),
recessive grid/axes, and direct value labels on bars (the "relief rule", since some
categorical hues sit below 3:1 on the light surface). PNGs render on the light
surface; the dashboard seats them on light cards so they read in either page theme.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .config import CHARTS_DIR

# --- validated palette (light mode) ------------------------------------------------
SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_MUTED = "#898781"
GRID = "#e1e0d9"

# Fixed hue per call type (identity, assigned once, never cycled).
CALL_TYPE_COLOR = {"internal": "#2a78d6", "external": "#1baf7a", "support": "#eb6834"}
CALL_TYPE_ORDER = ["internal", "support", "external"]

# Per-utterance sentiment = status colors (good / muted / critical).
SENTIMENT_COLOR = {"positive": "#0ca30c", "neutral": "#898781", "negative": "#d03b3b"}

# 6-level overallSentiment = intuitive red->green diverging ramp.
OVERALL_COLOR = {
    "very-negative": "#b3261e",
    "negative": "#e34948",
    "mixed-negative": "#eb6834",
    "mixed-positive": "#1baf7a",
    "positive": "#008300",
    "very-positive": "#006300",
}


def _style_ax(ax: plt.Axes) -> None:
    ax.set_facecolor(SURFACE)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(GRID)
    ax.tick_params(colors=INK_MUTED, labelsize=9)
    ax.yaxis.label.set_color(INK_MUTED)
    ax.xaxis.label.set_color(INK_MUTED)
    ax.grid(axis="y", color=GRID, linewidth=0.8, alpha=0.9)
    ax.set_axisbelow(True)


def _new_fig(w: float = 7.5, h: float = 4.2) -> tuple[plt.Figure, plt.Axes]:
    fig, ax = plt.subplots(figsize=(w, h), dpi=130)
    fig.patch.set_facecolor(SURFACE)
    _style_ax(ax)
    return fig, ax


def _save(fig: plt.Figure, name: str, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / name
    fig.tight_layout()
    fig.savefig(path, facecolor=SURFACE, bbox_inches="tight")
    plt.close(fig)
    return path


def sentiment_by_call_type(agg: pd.DataFrame, out_dir: Path = CHARTS_DIR) -> Path:
    df = agg.set_index("call_type").reindex(CALL_TYPE_ORDER)
    fig, ax = _new_fig()
    bars = ax.bar(
        df.index,
        df["mean_sentiment_score"],
        color=[CALL_TYPE_COLOR[c] for c in df.index],
        width=0.6,
    )
    for rect, val in zip(bars, df["mean_sentiment_score"], strict=True):
        ax.text(
            rect.get_x() + rect.get_width() / 2,
            rect.get_height() + 0.05,
            f"{val:.2f}",
            ha="center",
            va="bottom",
            color=INK,
            fontsize=10,
            fontweight="bold",
        )
    ax.set_ylabel("mean sentimentScore (1–5)")
    ax.set_title("Average call sentiment by call type", color=INK, fontsize=12, loc="left")
    ax.set_ylim(0, 5)
    return _save(fig, "sentiment_by_call_type.png", out_dir)


def overall_sentiment_distribution(dist: pd.DataFrame, out_dir: Path = CHARTS_DIR) -> Path:
    """Stacked bars: share of each 6-level sentiment label within each call type."""
    df = dist.set_index("overall_sentiment")
    call_types = [c for c in CALL_TYPE_ORDER if c in df.columns]
    shares = df[call_types].div(df[call_types].sum(axis=0), axis=1)
    fig, ax = _new_fig(7.5, 4.6)
    bottom = np.zeros(len(call_types))
    for label in OVERALL_COLOR:
        if label not in shares.index:
            continue
        vals = np.asarray(shares.loc[label].reindex(call_types), dtype=float)
        ax.bar(call_types, vals, bottom=bottom, color=OVERALL_COLOR[label], width=0.6, label=label)
        bottom += vals
    ax.set_ylabel("share of calls")
    ax.set_ylim(0, 1)
    ax.set_title("Sentiment mix by call type", color=INK, fontsize=12, loc="left")
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.12),
        ncol=3,
        frameon=False,
        fontsize=8,
        labelcolor=INK,
    )
    return _save(fig, "overall_sentiment_distribution.png", out_dir)


def negative_share(shares: pd.DataFrame, out_dir: Path = CHARTS_DIR) -> Path:
    df = shares.set_index("call_type").reindex(CALL_TYPE_ORDER)
    fig, ax = _new_fig()
    bottom = np.zeros(len(df.index))
    for sentiment in ("positive", "neutral", "negative"):
        if sentiment not in df.columns:
            continue
        vals = np.asarray(df[sentiment], dtype=float)
        ax.bar(
            df.index,
            vals,
            bottom=bottom,
            color=SENTIMENT_COLOR[sentiment],
            width=0.6,
            label=sentiment,
        )
        bottom += vals
    ax.set_ylabel("share of utterances")
    ax.set_ylim(0, 1)
    ax.set_title("Per-utterance sentiment mix by call type", color=INK, fontsize=12, loc="left")
    ax.legend(loc="upper right", frameon=False, fontsize=8, labelcolor=INK)
    return _save(fig, "negative_share.png", out_dir)


def arc_by_call_type(arc: pd.DataFrame, out_dir: Path = CHARTS_DIR) -> Path:
    df = arc.set_index("call_type").reindex(CALL_TYPE_ORDER)
    fig, ax = _new_fig()
    bars = ax.bar(df.index, df["mean"], color=[CALL_TYPE_COLOR[c] for c in df.index], width=0.6)
    for rect, val in zip(bars, df["mean"], strict=True):
        ax.text(
            rect.get_x() + rect.get_width() / 2,
            rect.get_height() + 0.005,
            f"+{val:.2f}",
            ha="center",
            va="bottom",
            color=INK,
            fontsize=10,
            fontweight="bold",
        )
    ax.set_ylabel("mean open→close sentiment shift")
    ax.set_title(
        "Sentiment recovery within calls (positive = ends better than it starts)",
        color=INK,
        fontsize=11,
        loc="left",
    )
    return _save(fig, "arc_by_call_type.png", out_dir)


def sentiment_trend(trend: pd.DataFrame, out_dir: Path = CHARTS_DIR) -> Path:
    """Two stacked panels sharing the x-axis (small multiples — NOT a dual axis)."""
    df = trend.copy()
    x = pd.to_datetime(df["start_dt"])
    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(8.0, 5.4), dpi=130, sharex=True, height_ratios=[3, 2]
    )
    fig.patch.set_facecolor(SURFACE)
    for ax in (ax1, ax2):
        _style_ax(ax)

    ax1.plot(x, df["mean_sentiment_score"], color="#2a78d6", linewidth=2, marker="o", markersize=5)
    ax1.set_ylabel("mean sentimentScore")
    ax1.set_title("Weekly sentiment vs. churn-signal volume", color=INK, fontsize=12, loc="left")

    ax2.bar(x, df["total_churn_signals"], color="#d03b3b", width=4.0, label="churn signals")
    ax2.set_ylabel("churn signals")
    ax2.tick_params(axis="x", rotation=0)
    ax2.set_xlabel("week")
    return _save(fig, "sentiment_trend.png", out_dir)


def churn_scores(scores: pd.DataFrame, out_dir: Path = CHARTS_DIR, top: int = 10) -> Path:
    df = scores.head(top).iloc[::-1]
    fig, ax = _new_fig(7.5, 4.8)
    bars = ax.barh(df["customer_domain"], df["risk_score"], color="#d03b3b", height=0.65)
    for rect, val in zip(bars, df["risk_score"], strict=True):
        ax.text(
            rect.get_width() + 0.01,
            rect.get_y() + rect.get_height() / 2,
            f"{val:.2f}",
            va="center",
            color=INK,
            fontsize=9,
            fontweight="bold",
        )
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_xlim(0, 1)
    ax.set_xlabel("churn-risk score (0–1)")
    ax.set_title("Top at-risk customer accounts", color=INK, fontsize=12, loc="left")
    return _save(fig, "churn_scores.png", out_dir)


def theme_distribution(theme_counts: pd.DataFrame, out_dir: Path = CHARTS_DIR) -> Path:
    df = theme_counts.copy()
    df.columns = ["theme", "count"]
    df = df.sort_values("count").iloc[-12:]
    fig, ax = _new_fig(8.0, 5.2)
    bars = ax.barh(df["theme"], df["count"], color="#2a78d6", height=0.7)
    for rect, val in zip(bars, df["count"], strict=True):
        ax.text(
            rect.get_width() + 0.2,
            rect.get_y() + rect.get_height() / 2,
            str(int(val)),
            va="center",
            color=INK,
            fontsize=9,
            fontweight="bold",
        )
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_xlabel("number of calls (primary theme)")
    ax.set_title("Calls per theme (Task 1 taxonomy)", color=INK, fontsize=12, loc="left")
    return _save(fig, "theme_distribution.png", out_dir)


def render_all(results: dict[str, object], out_dir: Path = CHARTS_DIR) -> dict[str, Path]:
    """Render every figure; returns name -> path for the report to embed."""
    return {
        "theme_distribution": theme_distribution(results["theme_counts"], out_dir),  # type: ignore[arg-type]
        "sentiment_by_call_type": sentiment_by_call_type(results["sentiment_by_call_type"], out_dir),  # type: ignore[arg-type]
        "overall_sentiment_distribution": overall_sentiment_distribution(results["sentiment_distribution"], out_dir),  # type: ignore[arg-type]
        "negative_share": negative_share(results["negative_share"], out_dir),  # type: ignore[arg-type]
        "arc_by_call_type": arc_by_call_type(results["arc_by_call_type"], out_dir),  # type: ignore[arg-type]
        "sentiment_trend": sentiment_trend(results["sentiment_trend"], out_dir),  # type: ignore[arg-type]
        "churn_scores": churn_scores(results["churn_scores"], out_dir),  # type: ignore[arg-type]
    }
