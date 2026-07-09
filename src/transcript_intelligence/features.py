"""Build the normalized records (calls / segments / key-moments) from RawCalls.

This is the single place raw utterances become analysis rows, so Task 2's sentiment
math and Task 3's insight math are guaranteed to see the same numbers.
"""

from __future__ import annotations

from .config import INCIDENT_KEYWORDS, INTERNAL_DOMAIN
from .ingest import RawCall, sentiment_ordinal
from .schemas import CallRecord, KeyMomentRecord, SegmentRecord

_SENTIMENT_VALUE = {"positive": 1, "neutral": 0, "negative": -1}


def _is_customer(speaker_email_domain: str | None, call_customer_domain: str | None) -> bool:
    if call_customer_domain is None or speaker_email_domain is None:
        return False
    return speaker_email_domain == call_customer_domain


def _norm(text: str) -> str:
    """Lower-case and strip to ascii letters (drops dots, apostrophes, spaces)."""
    return "".join(ch for ch in text.lower() if ch.isalpha())


def _email_tokens(local: str) -> list[str]:
    """Name tokens (len >= 3) from an email local-part, e.g. ``t.hargrove`` -> [hargrove]."""
    return [tok for tok in local.replace(".", " ").replace("_", " ").split() if len(tok) >= 3]


def speaker_domain(speaker_name: str, call: RawCall) -> str | None:
    """Resolve a transcript ``speaker_name`` to an attendee email domain, or ``None``.

    Email local-parts use surnames/initials (``t.hargrove`` for "Thomas Hargrove",
    ``kevin.obrien`` for "Kevin O'Brien"), so we match on surname *tokens* appearing in
    the normalized speaker name rather than reconstructing the full name. Unmatched
    speakers return ``None`` (treated as non-customer for talk-ratio purposes).
    """
    norm_name = _norm(speaker_name)
    if not norm_name:
        return None
    for email in call.meeting.allEmails:
        if "@" not in email:
            continue
        local, domain = email.rsplit("@", 1)
        if any(tok in norm_name for tok in _email_tokens(local)):
            return domain.lower()
    return None


def build_segments(call: RawCall) -> list[SegmentRecord]:
    resolved: dict[str, str | None] = {}
    records: list[SegmentRecord] = []
    for line in call.transcript.data:
        if line.speaker_name not in resolved:
            resolved[line.speaker_name] = speaker_domain(line.speaker_name, call)
        domain = resolved[line.speaker_name]
        is_customer = _is_customer(domain, call.customer_domain)
        records.append(
            SegmentRecord(
                call_id=call.call_id,
                call_type=call.call_type,
                index=line.index,
                speaker_name=line.speaker_name,
                speaker_id=line.speaker_id,
                is_customer=is_customer,
                sentiment_type=line.sentimentType,
                sentiment_value=_SENTIMENT_VALUE.get(line.sentimentType, 0),
                time=line.time,
                end_time=line.endTime,
                duration=max(0.0, line.endTime - line.time),
            )
        )
    return records


def build_key_moments(call: RawCall) -> list[KeyMomentRecord]:
    return [
        KeyMomentRecord(
            call_id=call.call_id,
            call_type=call.call_type,
            customer_domain=call.customer_domain,
            type=km.type,
            time=km.time,
            speaker=km.speaker,
            text=km.text,
        )
        for km in call.summary.keyMoments
    ]


def _sentiment_arc(segments: list[SegmentRecord]) -> float:
    """Mean sentiment of the final third minus the first third (positive = recovers)."""
    n = len(segments)
    if n < 3:
        return 0.0
    third = max(1, n // 3)
    ordered = sorted(segments, key=lambda s: s.time)
    open_mean = sum(s.sentiment_value for s in ordered[:third]) / third
    close_mean = sum(s.sentiment_value for s in ordered[-third:]) / third
    return round(close_mean - open_mean, 4)


def _talk_ratio_customer(segments: list[SegmentRecord]) -> float:
    total = sum(s.duration for s in segments)
    if total <= 0:
        return 0.0
    customer = sum(s.duration for s in segments if s.is_customer)
    return round(customer / total, 4)


def _is_incident_related(call: RawCall) -> bool:
    haystack = (call.meeting.title + " " + call.summary.summary).lower()
    return any(kw in haystack for kw in INCIDENT_KEYWORDS)


def build_call_record(call: RawCall, segments: list[SegmentRecord]) -> CallRecord:
    n = len(segments)
    n_pos = sum(1 for s in segments if s.sentiment_type == "positive")
    n_neu = sum(1 for s in segments if s.sentiment_type == "neutral")
    n_neg = sum(1 for s in segments if s.sentiment_type == "negative")
    km_counts: dict[str, int] = {}
    for km in call.summary.keyMoments:
        km_counts[km.type] = km_counts.get(km.type, 0) + 1

    return CallRecord(
        call_id=call.call_id,
        title=call.meeting.title,
        call_type=call.call_type,
        customer_domain=call.customer_domain,
        start_time=call.meeting.startTime,
        end_time=call.meeting.endTime,
        duration_min=call.meeting.duration,
        n_attendees=len(call.meeting.allEmails),
        host=call.meeting.host,
        overall_sentiment=call.summary.overallSentiment,
        overall_sentiment_ordinal=sentiment_ordinal(call.summary.overallSentiment),
        sentiment_score=call.summary.sentimentScore,
        n_segments=n,
        n_positive=n_pos,
        n_neutral=n_neu,
        n_negative=n_neg,
        neg_share=round(n_neg / n, 4) if n else 0.0,
        sentiment_arc=_sentiment_arc(segments),
        talk_ratio_customer=_talk_ratio_customer(segments),
        n_action_items=len(call.summary.actionItems),
        n_churn_signal=km_counts.get("churn_signal", 0),
        n_concern=km_counts.get("concern", 0),
        n_technical_issue=km_counts.get("technical_issue", 0),
        n_feature_gap=km_counts.get("feature_gap", 0),
        n_positive_pivot=km_counts.get("positive_pivot", 0),
        n_praise=km_counts.get("praise", 0),
        n_pricing_offer=km_counts.get("pricing_offer", 0),
        n_action_item_moment=km_counts.get("action_item", 0),
        is_incident_related=_is_incident_related(call),
    )


__all__ = [
    "INTERNAL_DOMAIN",
    "build_call_record",
    "build_key_moments",
    "build_segments",
]
