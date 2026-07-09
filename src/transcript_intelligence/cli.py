"""Command-line entry point.

python -m transcript_intelligence run          # full pipeline (default)
python -m transcript_intelligence run --force   # ignore parquet cache, rebuild
python -m transcript_intelligence build         # just build the enriched tables
python -m transcript_intelligence categorize     # print theme counts
python -m transcript_intelligence sentiment       # print sentiment-by-call-type
python -m transcript_intelligence insights         # print churn + incident summary
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import cast

from . import pipeline


def _cmd_run(args: argparse.Namespace) -> int:
    summary = pipeline.run_full(force=args.force)
    print(json.dumps(summary, indent=2))
    problems = cast("list[str]", summary["sanity_problems"])
    if problems:
        print("\nSANITY CHECK FAILURES:", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 1
    print("\nOK — reports written to reports/.")
    return 0


def _cmd_build(args: argparse.Namespace) -> int:
    enr = pipeline.build_enriched(force=args.force)
    print(f"Built enriched tables: {len(enr.calls)} calls, {len(enr.segments)} segments.")
    for p in pipeline.run_sanity_checks(enr):
        print(f"  WARN: {p}", file=sys.stderr)
    return 0


def _cmd_categorize(_: argparse.Namespace) -> int:
    enr = pipeline.build_enriched()
    print(enr.themes["primary_theme"].value_counts().to_string())
    return 0


def _cmd_sentiment(_: argparse.Namespace) -> int:
    from . import sentiment

    enr = pipeline.build_enriched()
    print(sentiment.by_call_type(enr.calls).to_string(index=False))
    return 0


def _cmd_insights(_: argparse.Namespace) -> int:
    from . import insights

    enr = pipeline.build_enriched()
    print("Top at-risk accounts:")
    print(insights.churn_risk_scores(enr.calls).head(10).to_string(index=False))
    ig = insights.incident_graph(enr.calls, enr.key_moments, enr.raw_by_id)
    blast = cast("list[str]", ig["blast_radius"])
    print(
        f"\nIncident blast radius: {ig['n_internal_calls']} internal calls -> "
        f"{ig['n_customer_calls']} customer calls across {len(blast)} accounts."
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="transcript_intelligence", description=__doc__)
    sub = parser.add_subparsers(dest="command")

    run = sub.add_parser("run", help="full pipeline: enrich -> analyze -> charts -> reports")
    run.add_argument("--force", action="store_true", help="rebuild the parquet cache")
    run.set_defaults(func=_cmd_run)

    build = sub.add_parser("build", help="build the enriched parquet tables only")
    build.add_argument("--force", action="store_true", help="rebuild the parquet cache")
    build.set_defaults(func=_cmd_build)

    for name, fn in (
        ("categorize", _cmd_categorize),
        ("sentiment", _cmd_sentiment),
        ("insights", _cmd_insights),
    ):
        p = sub.add_parser(name)
        p.set_defaults(func=fn)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        args.func = _cmd_run
        args.force = False
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
