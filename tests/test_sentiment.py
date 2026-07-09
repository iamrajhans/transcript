"""Task 2/3: aggregation math is internally consistent."""

from __future__ import annotations

import pytest

from transcript_intelligence import pipeline, sentiment
from transcript_intelligence.insights import churn_risk_scores, meeting_hygiene


@pytest.fixture(scope="module")
def enr() -> pipeline.Enriched:
    return pipeline.build_enriched(force=True)


def test_sanity_checks_pass(enr: pipeline.Enriched) -> None:
    assert pipeline.run_sanity_checks(enr) == []


def test_sentiment_by_call_type_covers_all(enr: pipeline.Enriched) -> None:
    agg = sentiment.by_call_type(enr.calls)
    assert set(agg["call_type"]) == {"internal", "support", "external"}
    assert agg["n_calls"].sum() == 100


def test_negative_share_rows_sum_to_one(enr: pipeline.Enriched) -> None:
    shares = sentiment.negative_share_by_call_type(enr.segments)
    numeric = shares.drop(columns=["call_type"])
    assert numeric.sum(axis=1).round(3).eq(1.0).all()


def test_arc_share_recovering_is_fraction(enr: pipeline.Enriched) -> None:
    arc = sentiment.arc_by_call_type(enr.calls)
    assert arc["share_recovering"].between(0, 1).all()


def test_churn_scores_ranked_and_bounded(enr: pipeline.Enriched) -> None:
    scores = churn_risk_scores(enr.calls)
    assert not scores.empty
    assert scores["risk_score"].between(0, 1).all()
    assert scores["risk_score"].is_monotonic_decreasing


def test_talk_ratio_internal_is_zero(enr: pipeline.Enriched) -> None:
    # No external attendee on internal calls -> customer talk ratio must be 0.
    internal = enr.calls[enr.calls["call_type"] == "internal"]
    assert (internal["talk_ratio_customer"] == 0).all()
    hygiene = meeting_hygiene(enr.calls)
    assert (hygiene["mean_talk_ratio_customer"] > 0).all()
