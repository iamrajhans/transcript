"""Central configuration: paths, the theme taxonomy, and tunable thresholds.

Everything that a reviewer might want to audit or tweak (where data lives, how raw
``topics`` map to themes, what counts as "at risk") lives here so the analysis
modules stay declarative.
"""

from __future__ import annotations

from pathlib import Path

# --------------------------------------------------------------------------- paths
PACKAGE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_ROOT.parents[1]

DATASET_DIR = PROJECT_ROOT / "dataset"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"

CALLS_PARQUET = PROCESSED_DIR / "calls.parquet"
SEGMENTS_PARQUET = PROCESSED_DIR / "segments.parquet"
KEY_MOMENTS_PARQUET = PROCESSED_DIR / "key_moments.parquet"
THEMES_PARQUET = PROCESSED_DIR / "call_themes.parquet"

INTERNAL_DOMAIN = "aegiscloud.com"

# --------------------------------------------------------------- ordinal sentiment
# summary.json overallSentiment is a 6-level ordinal; map to a signed scale for math.
OVERALL_SENTIMENT_ORDER: dict[str, int] = {
    "very-negative": -3,
    "negative": -2,
    "mixed-negative": -1,
    "mixed-positive": 1,
    "positive": 2,
    "very-positive": 3,
}

# --------------------------------------------------------------------- taxonomy
# Ordered list of (theme, keyword-substrings). A raw ``topic`` string (lower-cased)
# is assigned to the FIRST theme whose any keyword is a substring. Order therefore
# encodes priority: put the more specific / higher-signal themes first.
THEME_RULES: list[tuple[str, list[str]]] = [
    (
        "Incident & Outage Response",
        [
            "outage",
            "incident",
            "postmortem",
            "post-mortem",
            "rca",
            "root cause",
            "war room",
            "remediation",
            "downtime",
            "reliability",
            "escalation",
            "service disruption",
        ],
    ),
    (
        "Compliance & Reporting",
        [
            "compliance",
            "soc 2",
            "soc2",
            "iso 27001",
            "iso27001",
            "audit",
            "reporting",
            "evidence",
            "control",
            "regulat",
            "gdpr",
            "hipaa",
            "attestation",
        ],
    ),
    (
        "Renewals & Churn Risk",
        [
            "renewal",
            "churn",
            "cancel",
            "contract",
            "retention",
            "at risk",
            "downgrade",
            "non-renewal",
        ],
    ),
    (
        "Pricing & Commercial",
        [
            "pricing",
            "price",
            "discount",
            "quote",
            "commercial",
            "upsell",
            "cross-sell",
            "expansion",
            "negotiat",
            "budget",
        ],
    ),
    (
        "Billing",
        ["billing", "invoice", "payment", "refund", "charge", "overage"],
    ),
    (
        "Identity, SSO & SAML",
        ["sso", "saml", "identity", "scim", "provisioning", "authentication", "mfa", "oauth"],
    ),
    (
        "Backup & Data Protection",
        [
            "backup",
            "restore",
            "recovery",
            "retention policy",
            "logvault",
            "data protection",
            "archive",
        ],
    ),
    (
        "Product Launch (Comply v2)",
        [
            "launch",
            "comply v2",
            "ga release",
            "general availability",
            "beta",
            "rollout plan",
            "go-live",
        ],
    ),
    (
        "Feature Requests & Gaps",
        [
            "feature request",
            "feature gap",
            "roadmap request",
            "enhancement",
            "missing",
            "workaround",
        ],
    ),
    (
        "Onboarding & Adoption",
        [
            "onboarding",
            "adoption",
            "training",
            "enablement",
            "implementation",
            "deployment",
            "setup",
        ],
    ),
    (
        "Roadmap & Planning",
        [
            "roadmap",
            "planning",
            "sprint",
            "retro",
            "standup",
            "backlog",
            "prioriti",
            "quarter",
            "all-hands",
            "all hands",
            "strategy",
        ],
    ),
    (
        "Competitive",
        ["competit", "competitor", "displacement", "rip and replace", "vs ", "alternative vendor"],
    ),
]

FALLBACK_THEME = "General / Other"
ALL_THEMES: list[str] = [t for t, _ in THEME_RULES] + [FALLBACK_THEME]

# ------------------------------------------------------------------- thresholds
CLUSTERING_K = 12  # KMeans clusters for the Task-1 validation pass
CHURN_TOP_N = 15  # accounts to surface in the at-risk table

# Detect-outage narrative markers (used by the cross-call incident graph, Task 3).
# Unambiguous incident language only — deliberately excludes the product name "Detect",
# which appears in 61/100 calls and would over-count. A call is incident-related if it
# contains ANY of these terms in its title or summary.
INCIDENT_KEYWORDS = [
    "outage",
    "war room",
    "post-incident",
    "root cause",
    " rca",
    "remediation",
    "event processing pipeline",
]

# Expected call-type split, asserted at the end of a full run as a data guardrail.
EXPECTED_CALL_TYPE_SPLIT = {"internal": 30, "support": 27, "external": 43}
