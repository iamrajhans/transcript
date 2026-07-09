"""Pydantic models for the six raw JSON files plus the normalized records.

Raw models mirror the on-disk shape and tolerate unexpected keys (``extra="ignore"``)
so a schema drift in one file never crashes the whole run. Normalized records
(:class:`CallRecord`, :class:`SegmentRecord`, :class:`KeyMomentRecord`) are the flat,
analysis-friendly rows that get written to parquet.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

# --------------------------------------------------------------------- raw models


class _Raw(BaseModel):
    model_config = ConfigDict(extra="ignore")


class MeetingInfo(_Raw):
    meetingId: str
    title: str
    organizerEmail: str = ""
    host: str = ""
    startTime: str
    endTime: str
    duration: float
    allEmails: list[str] = Field(default_factory=list)
    invitees: list[str] = Field(default_factory=list)


class TranscriptLine(_Raw):
    sentence: str
    speaker_name: str = ""
    speaker_id: int = -1
    sentimentType: str = "neutral"
    time: float = 0.0
    endTime: float = 0.0
    averageConfidence: float = 0.0
    index: int = 0


class Transcript(_Raw):
    data: list[TranscriptLine] = Field(default_factory=list)


class KeyMoment(_Raw):
    time: float = 0.0
    text: str = ""
    type: str = "unknown"
    speaker: str = ""


class Summary(_Raw):
    summary: str = ""
    actionItems: list[str] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list)
    overallSentiment: str = "mixed-positive"
    sentimentScore: float = 0.0
    keyMoments: list[KeyMoment] = Field(default_factory=list)


class Event(_Raw):
    participantName: str = ""
    timestamp: int = 0
    type: str = ""
    time: float = 0.0


# ------------------------------------------------------------- normalized records


class CallRecord(BaseModel):
    """One row per call in ``calls.parquet``."""

    call_id: str
    title: str
    call_type: str  # internal | support | external
    customer_domain: str | None
    start_time: str
    end_time: str
    duration_min: float
    n_attendees: int
    host: str
    # sentiment (from summary.json)
    overall_sentiment: str
    overall_sentiment_ordinal: int
    sentiment_score: float
    # derived counts / features (filled by features.py)
    n_segments: int = 0
    n_positive: int = 0
    n_neutral: int = 0
    n_negative: int = 0
    neg_share: float = 0.0
    sentiment_arc: float = 0.0  # close-minus-open mean sentiment
    talk_ratio_customer: float = 0.0  # customer share of speaking time (external/support)
    n_action_items: int = 0
    # keyMoment densities
    n_churn_signal: int = 0
    n_concern: int = 0
    n_technical_issue: int = 0
    n_feature_gap: int = 0
    n_positive_pivot: int = 0
    n_praise: int = 0
    n_pricing_offer: int = 0
    n_action_item_moment: int = 0
    is_incident_related: bool = False


class SegmentRecord(BaseModel):
    """One row per utterance in ``segments.parquet``."""

    call_id: str
    call_type: str
    index: int
    speaker_name: str
    speaker_id: int
    is_customer: bool
    sentiment_type: str
    sentiment_value: int  # positive=1, neutral=0, negative=-1
    time: float
    end_time: float
    duration: float


class KeyMomentRecord(BaseModel):
    """One row per keyMoment in ``key_moments.parquet``."""

    call_id: str
    call_type: str
    customer_domain: str | None
    type: str
    time: float
    speaker: str
    text: str
