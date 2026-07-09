"""Task 2 — sentiment across call types and over time.

Pure readers of the enriched tables (``calls`` / ``segments`` / ``key_moments``).
Every function returns a tidy DataFrame that both the report prose and the charts
consume, so the numbers on the page always match the numbers in the figures.
"""

from __future__ import annotations

import pandas as pd


def by_call_type(calls: pd.DataFrame) -> pd.DataFrame:
    """Mean sentiment score, ordinal, negative-sentence share and arc, per call type."""
    agg = (
        calls.groupby("call_type")
        .agg(
            n_calls=("call_id", "count"),
            mean_sentiment_score=("sentiment_score", "mean"),
            mean_sentiment_ordinal=("overall_sentiment_ordinal", "mean"),
            mean_neg_share=("neg_share", "mean"),
            mean_sentiment_arc=("sentiment_arc", "mean"),
            mean_churn_signals=("n_churn_signal", "mean"),
            mean_feature_gaps=("n_feature_gap", "mean"),
        )
        .round(3)
        .reset_index()
    )
    return agg.sort_values("mean_sentiment_score").reset_index(drop=True)


def overall_sentiment_distribution(calls: pd.DataFrame) -> pd.DataFrame:
    """Counts of the 6-level ``overallSentiment`` label, cross-tabbed by call type."""
    order = [
        "very-negative",
        "negative",
        "mixed-negative",
        "mixed-positive",
        "positive",
        "very-positive",
    ]
    ct = pd.crosstab(calls["overall_sentiment"], calls["call_type"])
    ct = ct.reindex(order).fillna(0).astype(int)
    return ct.reset_index()


def negative_share_by_call_type(segments: pd.DataFrame) -> pd.DataFrame:
    """Share of utterances of each sentiment class, per call type (from segments)."""
    counts = segments.groupby(["call_type", "sentiment_type"]).size().unstack(fill_value=0)
    shares = counts.div(counts.sum(axis=1), axis=0).round(4)
    return shares.reset_index()


def sentiment_trend_over_time(calls: pd.DataFrame, freq: str = "W") -> pd.DataFrame:
    """Weekly mean sentiment score + churn/feature-gap density, for the trend line.

    ``startTime`` spans Feb–Apr 2026, so this exposes the dip around the Detect-outage
    window when read alongside the incident graph.
    """
    df = calls.copy()
    df["start_dt"] = pd.to_datetime(df["start_time"], utc=True, errors="coerce")
    df = df.dropna(subset=["start_dt"]).set_index("start_dt").sort_index()
    trend = (
        df.resample(freq)
        .agg(
            n_calls=("call_id", "count"),
            mean_sentiment_score=("sentiment_score", "mean"),
            total_churn_signals=("n_churn_signal", "sum"),
            total_feature_gaps=("n_feature_gap", "sum"),
        )
        .dropna(subset=["mean_sentiment_score"])
        .round(3)
        .reset_index()
    )
    return trend


def arc_by_call_type(calls: pd.DataFrame) -> pd.DataFrame:
    """Distribution of the open->close sentiment arc, summarized per call type.

    Positive arc = the conversation recovers by the end (e.g. a support case gets
    resolved). This is the "resolution quality" signal.
    """
    return (
        calls.groupby("call_type")["sentiment_arc"]
        .agg(mean="mean", median="median", share_recovering=lambda s: (s > 0).mean())
        .round(3)
        .reset_index()
    )
