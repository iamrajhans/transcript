"""Ingest + call-type derivation: the split is the load-bearing invariant."""

from __future__ import annotations

from transcript_intelligence.config import EXPECTED_CALL_TYPE_SPLIT, INTERNAL_DOMAIN
from transcript_intelligence.ingest import (
    RawCall,
    derive_call_type,
    load_all,
    sentiment_ordinal,
)
from transcript_intelligence.schemas import MeetingInfo


def _meeting(title: str, emails: list[str]) -> MeetingInfo:
    return MeetingInfo(
        meetingId="x",
        title=title,
        startTime="2026-03-01T00:00:00.000Z",
        endTime="2026-03-01T00:30:00.000Z",
        duration=30.0,
        allEmails=emails,
    )


def test_internal_when_all_aegis() -> None:
    m = _meeting("Sprint Planning", ["a@aegiscloud.com", "b@aegiscloud.com"])
    assert derive_call_type(m) == ("internal", None)


def test_support_when_case_prefix_and_external_domain() -> None:
    m = _meeting("Support Case #1234 - Acme Billing", ["a@aegiscloud.com", "j@acme.com"])
    assert derive_call_type(m) == ("support", "acme.com")


def test_external_when_domain_and_no_case_prefix() -> None:
    for title in ["Aegis / Acme - Renewal", "URGENT: Acme down", "ESCALATION: Acme"]:
        assert derive_call_type(_meeting(title, ["a@aegiscloud.com", "j@acme.com"])) == (
            "external",
            "acme.com",
        )


def test_sentiment_ordinal_monotonic() -> None:
    assert sentiment_ordinal("very-negative") < sentiment_ordinal("mixed-negative") < 0
    assert 0 < sentiment_ordinal("mixed-positive") < sentiment_ordinal("very-positive")
    assert sentiment_ordinal("nonsense") == 0


def test_full_dataset_split(raw_calls: list[RawCall]) -> None:
    assert len(raw_calls) == 100
    split: dict[str, int] = {}
    for call in raw_calls:
        split[call.call_type] = split.get(call.call_type, 0) + 1
    assert split == EXPECTED_CALL_TYPE_SPLIT


def test_customer_domain_is_external_only(raw_calls: list[RawCall]) -> None:
    for call in raw_calls:
        if call.call_type == "internal":
            assert call.customer_domain is None
        else:
            assert call.customer_domain and call.customer_domain != INTERNAL_DOMAIN


def test_load_all_matches_load(raw_calls: list[RawCall]) -> None:
    assert load_all()[0].call_id == raw_calls[0].call_id
