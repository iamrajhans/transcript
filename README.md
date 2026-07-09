# Transcript Intelligence

An offline-first pipeline that turns **100 raw call transcripts** from Aegis Cloud (a B2B
security-SaaS company) into three deliverables from a single shared, enriched dataset:

1. **Categorization** — consolidate 351 granular topics into a 12-theme taxonomy.
2. **Sentiment analysis across call types** — with interpretation, not just charts.
3. **Stakeholder insights** — churn-risk scoring, a cross-call incident graph, a
   feature-gap backlog, and meeting-efficiency metrics.

The pipeline runs **fully offline** — no API key required. Rich pre-labeled metadata already
exists in the data (per-utterance sentiment, `keyMoments`, `overallSentiment`, `topics`), so a
hybrid rules-first approach hits the brief deterministically and auditably. An LLM path is left
as optional enrichment (`pip install .[llm]`, used only if `ANTHROPIC_API_KEY` is set).

## Findings (TL;DR)

- **Call type is not a field — it's derived** from title + attendee email domains. The split is
  **30 internal · 27 support · 43 external**.
- **A multi-day Detect pipeline outage is the dataset's narrative spine.** Weekly mean sentiment
  collapses the week of **2026-03-15** exactly as churn-signal volume spikes, then recovers. One
  incident touched **~25 distinct customer accounts** across 40 customer-facing escalations.
- **Support calls are the most negative** (mean sentiment 2.94) — but **every call type ends
  better than it starts** (positive open→close arc), so that negativity is being *resolved
  in-call*, not festering. The signal to watch is negativity leaking into renewal calls.
- **Top at-risk accounts** (churn-risk score): Northstar Pharma, Ridgeline Logistics, Nova Retail,
  Summit Trust, Vanta Health.

The full write-up is in [`reports/report.md`](reports/report.md); an interactive dashboard is in
[`reports/dashboard.html`](reports/dashboard.html).

## Quickstart

```bash
make setup     # create .venv and install (editable) with dev extras
make run       # full pipeline -> data/processed/*.parquet + reports/*
make test      # pytest (call-type derivation, taxonomy, aggregation math)
make lint      # ruff + black --check + mypy
```

Or with Docker (no local Python needed):

```bash
docker compose run --rm pipeline     # writes reports/ and data/ back to the host
```

### CLI

```bash
python -m transcript_intelligence run [--force]   # full pipeline (default command)
python -m transcript_intelligence build           # build enriched parquet only
python -m transcript_intelligence categorize      # theme counts
python -m transcript_intelligence sentiment       # sentiment by call type
python -m transcript_intelligence insights        # churn + incident summary
```

## How it works

```
dataset/<ULID>/*.json  (raw, read-only)
        │
        ▼
[1] ingest ─ validate (pydantic) · derive call_type · normalize
        ▼
   enriched tables (built once, cached to data/processed/):
     • calls.parquet        1 row / call   (metadata, call_type, sentiment, derived features)
     • segments.parquet     1 row / utterance (speaker, sentiment, timing, is_customer)
     • key_moments.parquet  exploded keyMoments (type, time, speaker)
     • call_themes.parquet  primary/secondary theme per call
        ▼
[2] categorize (Task 1) ┐
[3] sentiment  (Task 2) ┼─ pure readers of the enriched tables
[4] insights   (Task 3) ┘
        ▼
[5] report ─ charts (PNG) + report.md + dashboard.html
```

Building the enriched tables once and having every analysis read them guarantees the numbers in
Task 2's charts match Task 3's insight math.

### Task 1 — categorization approach

The calls already carry 351 human/LLM-authored `topics`, so the problem is **consolidation, not
extraction**. Two independent passes are reconciled in the report:

- **Primary (rules):** each raw topic is mapped to one of 12 themes by keyword substrings in
  [`config.THEME_RULES`](src/transcript_intelligence/config.py) — transparent and deterministic.
  Each call gets a primary + secondary theme by vote.
- **Validation (unsupervised):** an independent TF-IDF + KMeans pass over transcript text checks
  the taxonomy isn't missing a real cluster.

## Project layout

```
src/transcript_intelligence/
  config.py     schemas.py    ingest.py     features.py
  categorize.py sentiment.py  insights.py   charts.py     report.py
  pipeline.py   cli.py
tests/          pytest suite (runs against the real dataset)
reports/        report.md, dashboard.html, charts/*.png   (committed outputs)
data/processed/ cached parquet                            (gitignored)
```

## Assumptions

- `call_type` derivation: no external attendee domain → `internal`; title starting `Support Case
  #NNNN` → `support`; otherwise (external domain present) → `external`.
- "Incident-related" uses unambiguous outage language and deliberately **excludes the product name
  *Detect*** (which appears in 61/100 calls) to avoid over-counting.
- Speaker→customer attribution matches transcript display names to attendee emails by surname
  token (email local-parts use surnames/initials); unmatched speakers count as Aegis-internal.
