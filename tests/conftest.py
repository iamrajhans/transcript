"""Shared fixtures. Tests run against the real ``dataset/`` folders (fast, no mocks)."""

from __future__ import annotations

import pytest

from transcript_intelligence.ingest import RawCall, load_all


@pytest.fixture(scope="session")
def raw_calls() -> list[RawCall]:
    return load_all()
