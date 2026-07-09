# Reproducible, offline run of the Transcript Intelligence pipeline.
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MPLBACKEND=Agg

WORKDIR /app

# Install dependencies first for better layer caching.
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --upgrade pip && pip install .

# Dataset and output dirs are mounted / created at run time.
COPY dataset ./dataset

# Default: run the full pipeline, writing to reports/ and data/processed/.
CMD ["python", "-m", "transcript_intelligence", "run", "--force"]
