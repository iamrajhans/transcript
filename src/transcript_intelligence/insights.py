"""Task 3 — additional stakeholder insights.

Implemented:
  1. churn_risk_scores  — ranked at-risk customer accounts (CS / renewals).
  2. incident_graph     — links the Detect-outage internal calls to the customer
                          escalations they caused (eng leads / execs).
Also implemented as lighter tables (described in the report):
  3. feature_gap_backlog — ranked product backlog from feature_gap moments (PMs).
  4. meeting_hygiene     — talk-ratio / action-items / punctuality (sales mgrs / ops).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import CHURN_TOP_N
from .ingest import RawCall


def _minmax(series: pd.Series) -> pd.Series:
    lo, hi = series.min(), series.max()
    if hi <= lo:
        return pd.Series(np.zeros(len(series)), index=series.index)
    return (series - lo) / (hi - lo)


def churn_risk_scores(calls: pd.DataFrame) -> pd.DataFrame:
    """Ranked at-risk accounts. Score blends four normalized signals per domain.

    Signals: churn-signal count, mean negative-sentence share, inverse mean sentiment,
    and support-case volume. Weighting favors explicit churn signals and low sentiment.
    """
    ext = calls[calls["call_type"].isin(["external", "support"])].copy()
    if ext.empty:
        return pd.DataFrame()
    grp = ext.groupby("customer_domain").agg(
        n_calls=("call_id", "count"),
        n_support_cases=("call_type", lambda s: (s == "support").sum()),
        total_churn_signals=("n_churn_signal", "sum"),
        mean_neg_share=("neg_share", "mean"),
        mean_sentiment_score=("sentiment_score", "mean"),
        total_feature_gaps=("n_feature_gap", "sum"),
    )
    grp["churn_norm"] = _minmax(grp["total_churn_signals"])
    grp["neg_norm"] = _minmax(grp["mean_neg_share"])
    grp["sentiment_norm"] = 1 - _minmax(grp["mean_sentiment_score"])
    grp["support_norm"] = _minmax(grp["n_support_cases"])
    grp["risk_score"] = (
        0.40 * grp["churn_norm"]
        + 0.25 * grp["sentiment_norm"]
        + 0.20 * grp["neg_norm"]
        + 0.15 * grp["support_norm"]
    ).round(3)
    out = grp.sort_values("risk_score", ascending=False).round(3).reset_index()
    return out.head(CHURN_TOP_N)


def incident_graph(
    calls: pd.DataFrame, key_moments: pd.DataFrame, raw_by_id: dict[str, RawCall]
) -> dict[str, object]:
    """Link Detect-outage internal calls to the customer escalations they caused.

    Returns a dict with an ordered ``timeline`` (all incident-tagged calls, internal
    and customer-facing, by start time) and the ``blast_radius`` (distinct external
    accounts touched). This quantifies the fallout of one incident across calls.
    """
    inc = calls[calls["is_incident_related"]].copy()
    inc["start_dt"] = pd.to_datetime(inc["start_time"], utc=True, errors="coerce")
    inc = inc.sort_values("start_dt")

    timeline = [
        {
            "call_id": row["call_id"],
            "start_time": row["start_time"],
            "call_type": row["call_type"],
            "title": row["title"],
            "customer_domain": row["customer_domain"],
            "sentiment_score": row["sentiment_score"],
            "n_churn_signal": int(row["n_churn_signal"]),
            "n_technical_issue": int(row["n_technical_issue"]),
        }
        for _, row in inc.iterrows()
    ]
    external_touched = sorted(
        {d for d in inc.loc[inc["call_type"] != "internal", "customer_domain"] if d}
    )
    return {
        "timeline": timeline,
        "n_internal_calls": int((inc["call_type"] == "internal").sum()),
        "n_customer_calls": int((inc["call_type"] != "internal").sum()),
        "blast_radius": external_touched,
    }


def feature_gap_backlog(key_moments: pd.DataFrame) -> pd.DataFrame:
    """Ranked product backlog: feature_gap moments grouped, with requesting accounts."""
    fg = key_moments[key_moments["type"] == "feature_gap"].copy()
    if fg.empty:
        return pd.DataFrame()
    grp = fg.groupby("customer_domain").agg(
        n_requests=("call_id", "count"),
        n_calls=("call_id", "nunique"),
        examples=("text", lambda s: " | ".join(s.head(2))),
    )
    return grp.sort_values("n_requests", ascending=False).reset_index()


def meeting_hygiene(calls: pd.DataFrame) -> pd.DataFrame:
    """Talk-ratio and action-item hygiene on external/support calls, per call type."""
    ext = calls[calls["call_type"].isin(["external", "support"])]
    return (
        ext.groupby("call_type")
        .agg(
            n_calls=("call_id", "count"),
            mean_talk_ratio_customer=("talk_ratio_customer", "mean"),
            mean_action_items=("n_action_items", "mean"),
            mean_duration_min=("duration_min", "mean"),
        )
        .round(3)
        .reset_index()
    )
