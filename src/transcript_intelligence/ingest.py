"""Stage 1: load raw transcript folders, validate, and derive call metadata.

The single most important derived field is ``call_type`` — it is *not* present in the
data and every downstream comparison in Task 2 depends on it. The derivation is
deliberately simple and auditable (see :func:`derive_call_type`).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from .config import DATASET_DIR, INTERNAL_DOMAIN, OVERALL_SENTIMENT_ORDER
from .schemas import Event, MeetingInfo, Summary, Transcript

_SUPPORT_TITLE_RE = re.compile(r"^support case #?\d+", re.IGNORECASE)


@dataclass(frozen=True)
class RawCall:
    """Parsed-and-validated bundle for a single transcript folder."""

    call_id: str
    path: Path
    meeting: MeetingInfo
    transcript: Transcript
    summary: Summary
    events: list[Event]
    call_type: str
    customer_domain: str | None


def _external_domains(emails: list[str]) -> list[str]:
    """Distinct non-Aegis email domains among the attendees (order-preserving)."""
    seen: dict[str, None] = {}
    for email in emails:
        if "@" not in email:
            continue
        domain = email.rsplit("@", 1)[1].lower()
        if domain != INTERNAL_DOMAIN:
            seen.setdefault(domain, None)
    return list(seen)


def derive_call_type(meeting: MeetingInfo) -> tuple[str, str | None]:
    """Return ``(call_type, customer_domain)``.

    Rules (checked in order):
      * no external attendee domain            -> ``internal`` (domain ``None``)
      * title starts with ``Support Case #NN`` -> ``support``
      * otherwise (external domain present)    -> ``external``  (Aegis / URGENT / ESCALATION titles)
    """
    external = _external_domains(meeting.allEmails)
    if not external:
        return "internal", None
    domain = external[0]
    if _SUPPORT_TITLE_RE.match(meeting.title.strip()):
        return "support", domain
    return "external", domain


def sentiment_ordinal(overall: str) -> int:
    """Map the 6-level ``overallSentiment`` string to a signed integer."""
    return OVERALL_SENTIMENT_ORDER.get(overall, 0)


def _load_json(path: Path) -> object:
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def load_call(folder: Path) -> RawCall:
    """Load and validate one ``dataset/<ULID>/`` folder into a :class:`RawCall`."""
    meeting = MeetingInfo.model_validate(_load_json(folder / "meeting-info.json"))
    transcript = Transcript.model_validate(_load_json(folder / "transcript.json"))
    summary = Summary.model_validate(_load_json(folder / "summary.json"))
    events_raw = _load_json(folder / "events.json")
    events = [Event.model_validate(e) for e in events_raw] if isinstance(events_raw, list) else []

    call_type, customer_domain = derive_call_type(meeting)
    return RawCall(
        call_id=folder.name,
        path=folder,
        meeting=meeting,
        transcript=transcript,
        summary=summary,
        events=events,
        call_type=call_type,
        customer_domain=customer_domain,
    )


def iter_call_folders(dataset_dir: Path = DATASET_DIR) -> list[Path]:
    """Return sorted transcript folders (those containing ``meeting-info.json``)."""
    return sorted(
        p for p in dataset_dir.iterdir() if p.is_dir() and (p / "meeting-info.json").exists()
    )


def load_all(dataset_dir: Path = DATASET_DIR) -> list[RawCall]:
    """Load every transcript folder under ``dataset_dir``."""
    return [load_call(folder) for folder in iter_call_folders(dataset_dir)]
