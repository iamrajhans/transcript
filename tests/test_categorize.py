"""Task 1: taxonomy mapping is deterministic and covers every call."""

from __future__ import annotations

from transcript_intelligence.categorize import build_theme_table, map_topic, themes_for_call
from transcript_intelligence.config import ALL_THEMES
from transcript_intelligence.ingest import RawCall


def test_map_topic_known_keywords() -> None:
    assert map_topic("compliance reporting") == "Compliance & Reporting"
    assert map_topic("outage remediation") == "Incident & Outage Response"
    assert map_topic("renewal negotiation") == "Renewals & Churn Risk"
    assert map_topic("SSO / SAML setup") == "Identity, SSO & SAML"


def test_map_topic_unknown_is_none() -> None:
    assert map_topic("xyzzy plugh") is None


def test_every_call_gets_a_primary_theme(raw_calls: list[RawCall]) -> None:
    table = build_theme_table(raw_calls)
    assert len(table) == 100
    assert table["primary_theme"].notna().all()
    assert set(table["primary_theme"]).issubset(set(ALL_THEMES))


def test_secondary_differs_from_primary(raw_calls: list[RawCall]) -> None:
    for call in raw_calls:
        primary, secondary, _ = themes_for_call(call)
        if secondary is not None:
            assert secondary != primary
