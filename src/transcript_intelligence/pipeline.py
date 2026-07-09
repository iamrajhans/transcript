"""Stage orchestration: build the enriched tables once (cached), then run analyses.

``build_enriched(force=False)`` is the spine — it loads the raw folders, writes the
three parquet tables, and returns them as DataFrames. Everything else reads those.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import categorize, insights, sentiment
from .config import (
    CALLS_PARQUET,
    EXPECTED_CALL_TYPE_SPLIT,
    KEY_MOMENTS_PARQUET,
    PROCESSED_DIR,
    SEGMENTS_PARQUET,
    THEMES_PARQUET,
)
from .features import build_call_record, build_key_moments, build_segments
from .ingest import RawCall, load_all


class Enriched:
    """In-memory bundle of the enriched tables plus the raw calls (for examples)."""

    def __init__(
        self,
        calls: pd.DataFrame,
        segments: pd.DataFrame,
        key_moments: pd.DataFrame,
        themes: pd.DataFrame,
        raw: list[RawCall],
    ) -> None:
        self.calls = calls
        self.segments = segments
        self.key_moments = key_moments
        self.themes = themes
        self.raw = raw
        self.raw_by_id: dict[str, RawCall] = {c.call_id: c for c in raw}


def _cache_exists() -> bool:
    return all(
        p.exists() for p in (CALLS_PARQUET, SEGMENTS_PARQUET, KEY_MOMENTS_PARQUET, THEMES_PARQUET)
    )


def build_enriched(force: bool = False) -> Enriched:
    """Build (or load cached) enriched tables. Always reloads raw for example lookups."""
    raw = load_all()

    if _cache_exists() and not force:
        calls = pd.read_parquet(CALLS_PARQUET)
        segments = pd.read_parquet(SEGMENTS_PARQUET)
        key_moments = pd.read_parquet(KEY_MOMENTS_PARQUET)
        themes = pd.read_parquet(THEMES_PARQUET)
        return Enriched(calls, segments, key_moments, themes, raw)

    call_rows: list[dict[str, object]] = []
    segment_rows: list[dict[str, object]] = []
    moment_rows: list[dict[str, object]] = []
    for call in raw:
        segs = build_segments(call)
        call_rows.append(build_call_record(call, segs).model_dump())
        segment_rows.extend(s.model_dump() for s in segs)
        moment_rows.extend(m.model_dump() for m in build_key_moments(call))

    calls = pd.DataFrame(call_rows)
    segments = pd.DataFrame(segment_rows)
    key_moments = pd.DataFrame(moment_rows)
    themes = categorize.build_theme_table(raw)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    calls.to_parquet(CALLS_PARQUET, index=False)
    segments.to_parquet(SEGMENTS_PARQUET, index=False)
    key_moments.to_parquet(KEY_MOMENTS_PARQUET, index=False)
    # theme_votes is a dict column -> stringify for parquet friendliness on reload.
    themes.assign(theme_votes=themes["theme_votes"].astype(str)).to_parquet(
        THEMES_PARQUET, index=False
    )

    return Enriched(calls, segments, key_moments, themes, raw)


def run_sanity_checks(enr: Enriched) -> list[str]:
    """Return a list of assertion messages (empty = all good)."""
    problems: list[str] = []
    if len(enr.calls) != 100:
        problems.append(f"expected 100 calls, got {len(enr.calls)}")
    split = enr.calls["call_type"].value_counts().to_dict()
    if {k: split.get(k, 0) for k in EXPECTED_CALL_TYPE_SPLIT} != EXPECTED_CALL_TYPE_SPLIT:
        problems.append(f"call_type split {split} != expected {EXPECTED_CALL_TYPE_SPLIT}")
    if enr.themes["primary_theme"].isna().any():
        problems.append("some calls have no primary theme")
    # sentiment aggregate cross-check: neg_share from calls vs recompute from segments
    seg_neg = (
        enr.segments.assign(is_neg=enr.segments["sentiment_type"] == "negative")
        .groupby("call_id")["is_neg"]
        .mean()
    )
    call_neg = enr.calls.set_index("call_id")["neg_share"].reindex(seg_neg.index)
    if not np.allclose(seg_neg.to_numpy(), call_neg.to_numpy(), atol=1e-3):
        problems.append("neg_share in calls.parquet disagrees with recompute from segments")
    return problems


def compute_analyses(enr: Enriched) -> dict[str, object]:
    """Run every Task 1/2/3 computation and return a dict of results for the report."""
    return {
        # Task 1
        "theme_counts": enr.themes["primary_theme"].value_counts().reset_index(),
        "theme_by_call_type": _theme_by_call_type(enr.themes),
        "cluster_validation": categorize.cluster_validation(enr.raw),
        "theme_examples": categorize.theme_examples(enr.themes, enr.raw_by_id),
        # Task 2
        "sentiment_by_call_type": sentiment.by_call_type(enr.calls),
        "sentiment_distribution": sentiment.overall_sentiment_distribution(enr.calls),
        "negative_share": sentiment.negative_share_by_call_type(enr.segments),
        "sentiment_trend": sentiment.sentiment_trend_over_time(enr.calls),
        "arc_by_call_type": sentiment.arc_by_call_type(enr.calls),
        # Task 3
        "churn_scores": insights.churn_risk_scores(enr.calls),
        "incident_graph": insights.incident_graph(enr.calls, enr.key_moments, enr.raw_by_id),
        "feature_gap_backlog": insights.feature_gap_backlog(enr.key_moments),
        "meeting_hygiene": insights.meeting_hygiene(enr.calls),
    }


def run_full(force: bool = False) -> dict[str, object]:
    """End-to-end: build enriched tables, run analyses, render charts + reports.

    Returns a summary dict (paths + sanity problems) for the CLI to print.
    """
    from . import charts, report

    enr = build_enriched(force=force)
    problems = run_sanity_checks(enr)
    results = compute_analyses(enr)
    chart_paths = charts.render_all(results)
    report_paths = report.write_reports(results, chart_paths)
    return {
        "n_calls": len(enr.calls),
        "call_type_split": enr.calls["call_type"].value_counts().to_dict(),
        "sanity_problems": problems,
        "charts": {k: str(v) for k, v in chart_paths.items()},
        "reports": {k: str(v) for k, v in report_paths.items()},
    }


def _theme_by_call_type(themes: pd.DataFrame) -> pd.DataFrame:
    return (
        pd.crosstab(themes["primary_theme"], themes["call_type"])
        .assign(total=lambda d: d.sum(axis=1))
        .sort_values("total", ascending=False)
        .reset_index()
    )
