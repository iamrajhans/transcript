"""Task 1 — categorize each call into a consolidated theme taxonomy.

Approach (documented in the report):
  * PRIMARY: deterministic rule mapping of the 351 granular ``topics`` onto ~12 themes
    via keyword substrings in :data:`config.THEME_RULES`. Transparent and auditable.
  * VALIDATION: an independent TF-IDF + KMeans pass over transcript text, used only to
    check the rule taxonomy isn't missing a real cluster and to surface examples.

The two are reconciled in the report; the rule mapping is the source of truth for the
per-call ``primary_theme`` / ``secondary_theme`` assignment.
"""

from __future__ import annotations

from collections import Counter

import pandas as pd

from .config import CLUSTERING_K, FALLBACK_THEME, THEME_RULES
from .ingest import RawCall


def map_topic(topic: str) -> str | None:
    """Map a single raw topic string to a theme, or ``None`` if no rule matches."""
    text = topic.lower()
    for theme, keywords in THEME_RULES:
        if any(kw in text for kw in keywords):
            return theme
    return None


def themes_for_call(call: RawCall) -> tuple[str, str | None, dict[str, int]]:
    """Return ``(primary_theme, secondary_theme, votes)`` for one call.

    Each raw topic casts a vote for its mapped theme; the title is folded in as an
    extra topic so calls with sparse ``topics`` still classify. The most-voted theme
    is primary, the runner-up (if any) is secondary.
    """
    votes: Counter[str] = Counter()
    for topic in [*call.summary.topics, call.meeting.title]:
        theme = map_topic(topic)
        if theme is not None:
            votes[theme] += 1
    if not votes:
        return FALLBACK_THEME, None, {}
    ranked = votes.most_common()
    primary = ranked[0][0]
    secondary = ranked[1][0] if len(ranked) > 1 else None
    return primary, secondary, dict(votes)


def build_theme_table(calls: list[RawCall]) -> pd.DataFrame:
    """One row per call with primary/secondary theme (written to ``call_themes.parquet``)."""
    rows = []
    for call in calls:
        primary, secondary, votes = themes_for_call(call)
        rows.append(
            {
                "call_id": call.call_id,
                "title": call.meeting.title,
                "call_type": call.call_type,
                "primary_theme": primary,
                "secondary_theme": secondary,
                "n_topics": len(call.summary.topics),
                "theme_votes": votes,
            }
        )
    return pd.DataFrame(rows)


def cluster_validation(calls: list[RawCall], k: int = CLUSTERING_K) -> pd.DataFrame:
    """Independent TF-IDF + KMeans pass; returns each cluster's top terms + size.

    This is a *validation/discovery* artifact, not the classification. If a cluster's
    top terms don't line up with any rule theme, that's a signal to extend the taxonomy.
    """
    from sklearn.cluster import KMeans
    from sklearn.feature_extraction.text import TfidfVectorizer

    docs = [
        " ".join(c.summary.topics) + " " + c.summary.summary + " " + c.meeting.title for c in calls
    ]
    vectorizer = TfidfVectorizer(max_features=2000, stop_words="english", ngram_range=(1, 2))
    matrix = vectorizer.fit_transform(docs)
    k = min(k, len(calls))
    model = KMeans(n_clusters=k, random_state=42, n_init=10)
    labels = model.fit_predict(matrix)

    terms = vectorizer.get_feature_names_out()
    rows = []
    for cluster_id in range(k):
        centroid = model.cluster_centers_[cluster_id]
        top_idx = centroid.argsort()[::-1][:8]
        rows.append(
            {
                "cluster": cluster_id,
                "size": int((labels == cluster_id).sum()),
                "top_terms": ", ".join(terms[i] for i in top_idx),
            }
        )
    return pd.DataFrame(rows).sort_values("size", ascending=False).reset_index(drop=True)


def theme_examples(
    theme_table: pd.DataFrame, calls_by_id: dict[str, RawCall], per_theme: int = 3
) -> dict[str, list[dict[str, str]]]:
    """For each theme, pick up to ``per_theme`` example calls with a representative quote."""
    examples: dict[str, list[dict[str, str]]] = {}
    for theme, group in theme_table.groupby("primary_theme"):
        picks = []
        for _, row in group.head(per_theme).iterrows():
            call = calls_by_id[row["call_id"]]
            quote = _representative_quote(call)
            picks.append(
                {
                    "call_id": call.call_id,
                    "title": call.meeting.title,
                    "call_type": call.call_type,
                    "summary": call.summary.summary.split(". ")[0][:200],
                    "quote": quote,
                }
            )
        examples[str(theme)] = picks
    return examples


def _representative_quote(call: RawCall) -> str:
    """First key-moment text, else the longest early utterance — a human-readable snippet."""
    if call.summary.keyMoments:
        return call.summary.keyMoments[0].text[:220]
    lines = sorted(call.transcript.data[:20], key=lambda line: len(line.sentence), reverse=True)
    return lines[0].sentence[:220] if lines else ""
