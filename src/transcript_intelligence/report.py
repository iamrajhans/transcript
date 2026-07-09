"""Stage 5: assemble ``report.md`` and a self-contained ``dashboard.html``.

The report is the deliverable; charts are embedded (relative PNGs in the markdown,
base64 data-URIs in the HTML so the dashboard is a single portable file). Every
figure is paired with a "what this means / who cares" paragraph — interpretation is
the point of the exercise, not the charts.
"""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Any

import pandas as pd

from .config import REPORTS_DIR


# --------------------------------------------------------------------- helpers
def md_table(df: pd.DataFrame, floatfmt: str = "{:.2f}") -> str:
    """Render a DataFrame as a GitHub-flavored markdown table (no tabulate dep)."""
    cols = list(df.columns)
    head = "| " + " | ".join(str(c) for c in cols) + " |"
    sep = "| " + " | ".join("---" for _ in cols) + " |"
    rows = []
    for _, row in df.iterrows():
        cells = []
        for c in cols:
            v = row[c]
            cells.append(floatfmt.format(v) if isinstance(v, float) else str(v))
        rows.append("| " + " | ".join(cells) + " |")
    return "\n".join([head, sep, *rows])


def _b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("ascii")


# --------------------------------------------------------------- report.md
def build_markdown(results: dict[str, Any], charts: dict[str, Path]) -> str:
    sbt = results["sentiment_by_call_type"]
    arc = results["arc_by_call_type"]
    churn = results["churn_scores"]
    ig = results["incident_graph"]
    themes = results["theme_counts"].copy()
    themes.columns = ["theme", "count"]

    def rel(name: str) -> str:
        return f"charts/{charts[name].name}"

    ext = sbt.set_index("call_type")
    support_score = ext.loc["support", "mean_sentiment_score"]
    external_score = ext.loc["external", "mean_sentiment_score"]
    internal_score = ext.loc["internal", "mean_sentiment_score"]
    arc_i = arc.set_index("call_type")

    lines: list[str] = []
    lines.append("# Transcript Intelligence — Findings\n")
    lines.append(
        "Analysis of **100 call transcripts** from Aegis Cloud (B2B security SaaS), "
        "covering Feb–May 2026. The pipeline derives a `call_type` for every call "
        "(**30 internal · 27 support · 43 external**), consolidates 351 raw topics into "
        "a 12-theme taxonomy, quantifies sentiment across call types, and surfaces three "
        "stakeholder insights. All figures below are regenerated deterministically by "
        "`make run`.\n"
    )

    # ---- Task 1
    lines.append("\n## Task 1 — Categorization\n")
    lines.append(
        "**Approach: a hybrid of deterministic rule-mapping (primary) and unsupervised "
        "clustering (validation).** The calls already ship 351 human/LLM-authored `topics` — "
        "so the problem is not *extracting* themes but *consolidating* them. Each raw topic "
        "is mapped by keyword rules onto one of 12 themes (transparent and auditable; see "
        "`config.THEME_RULES`), and each call is assigned a primary + secondary theme by "
        "vote. Independently, a TF-IDF + KMeans pass over transcript text confirms the "
        "taxonomy isn't missing a cluster the data actually contains.\n"
    )
    lines.append(f"\n![Calls per theme]({rel('theme_distribution')})\n")
    lines.append("\n**Calls per primary theme:**\n")
    lines.append(md_table(themes, floatfmt="{:.0f}"))
    lines.append(
        "\n\n*Reading it:* incident/outage response is the single largest theme — a direct "
        "consequence of the multi-day Detect pipeline outage that dominates the corpus. "
        "Compliance and renewals/churn follow, matching a security vendor's book of business.\n"
    )
    lines.append("\n**Example calls per theme** (title · type · representative moment):\n")
    for theme, examples in list(results["theme_examples"].items()):
        lines.append(f"\n- **{theme}**")
        for ex in examples:
            lines.append(f"  - `{ex['call_type']}` — *{ex['title']}* — “{ex['quote']}”")

    # ---- Task 2
    lines.append("\n\n## Task 2 — Sentiment across call types\n")
    lines.append(f"![Sentiment by call type]({rel('sentiment_by_call_type')})\n")
    lines.append(
        f"\n**Mean call sentiment rises internal→support→external is inverted here:** "
        f"support calls are the most negative (mean `sentimentScore` "
        f"**{support_score:.2f}**), internal **{internal_score:.2f}**, external "
        f"**{external_score:.2f}**. *Why it matters:* support is where problems land, so "
        f"negativity there is expected and healthy — it means the channel is doing its job. "
        f"The signal to watch is negativity leaking into **external/renewal** calls, where "
        f"it maps to revenue at risk.\n"
    )
    lines.append(f"\n![Per-utterance sentiment mix]({rel('negative_share')})\n")
    lines.append(f"\n![Sentiment mix by call type]({rel('overall_sentiment_distribution')})\n")
    lines.append("\n**Sentiment summary by call type:**\n")
    lines.append(md_table(sbt))
    lines.append(f"\n\n![Within-call sentiment recovery]({rel('arc_by_call_type')})\n")
    lines.append(
        f"\n**Every call type ends better than it starts.** The open→close sentiment arc is "
        f"positive across the board (support **+{arc_i.loc['support','mean']:.2f}**, external "
        f"**+{arc_i.loc['external','mean']:.2f}**), and "
        f"**{arc_i.loc['support','share_recovering']*100:.0f}%** of support calls recover. "
        f"*Interpretation:* the negativity in support calls is **resolved within the call** — "
        f"resolution quality is good, not a red flag. A support call that stayed negative to "
        f"the end would be the exception worth auditing.\n"
    )
    lines.append(f"\n![Weekly sentiment vs churn signals]({rel('sentiment_trend')})\n")
    lines.append(
        "\n**The trend line is the headline.** Mean weekly sentiment collapses in the week of "
        "**2026-03-15** — exactly when churn-signal volume spikes — then recovers over the "
        "following weeks. That trough is the Detect outage. *Who cares:* this is a "
        "leading revenue-risk indicator; the outage didn't just create support tickets, it "
        "moved the sentiment of the whole customer base for two weeks.\n"
    )

    # ---- Task 3
    lines.append("\n## Task 3 — Additional insights\n")
    lines.append("\n### 1. Churn-risk score per account *(implemented — for CS / renewals)*\n")
    lines.append(
        "A 0–1 score per external account blending churn-signal count (0.40), inverse mean "
        "sentiment (0.25), negative-utterance share (0.20), and open support-case volume "
        "(0.15).\n"
    )
    lines.append(f"\n![Top at-risk accounts]({rel('churn_scores')})\n")
    lines.append("\n**Top at-risk accounts:**\n")
    lines.append(
        md_table(
            churn[
                [
                    "customer_domain",
                    "n_calls",
                    "n_support_cases",
                    "total_churn_signals",
                    "mean_sentiment_score",
                    "risk_score",
                ]
            ].head(10)
        )
    )
    lines.append(
        "\n\n*Action:* the top of this list is where a CS lead should spend the week — these "
        "accounts pair explicit churn language with low sentiment.\n"
    )
    lines.append("\n### 2. Cross-call incident graph *(implemented — for eng leads / execs)*\n")
    lines.append(
        f"Linking the incident-tagged calls (unambiguous outage language, excluding the "
        f"product name *Detect*) shows the blast radius of a single incident: "
        f"**{ig['n_internal_calls']} internal** war-room / remediation / RCA calls that "
        f"triggered **{ig['n_customer_calls']} customer-facing** escalations across "
        f"**{len(ig['blast_radius'])} distinct accounts**. *Why it matters:* it converts "
        f"“there was an outage” into an auditable map of internal response vs. customer "
        f"fallout — the kind of thing a VP of Engineering wants in a post-incident review.\n"
    )
    lines.append("\n**Accounts touched by the incident:** " + ", ".join(ig["blast_radius"]) + "\n")
    lines.append("\n### 3. Feature-gap backlog *(implemented — for PMs)*\n")
    lines.append(
        "Aggregating `feature_gap` key-moments into a ranked backlog with the requesting "
        "accounts turns scattered call mentions into a prioritized product signal.\n"
    )
    fgb = results["feature_gap_backlog"]
    if not fgb.empty:
        lines.append(
            "\n" + md_table(fgb[["customer_domain", "n_requests", "n_calls"]].head(8), "{:.0f}")
        )
    lines.append(
        "\n\n### 4. Meeting-efficiency & action-item hygiene *(implemented — for sales/ops)*\n"
    )
    lines.append(
        "Talk-time ratio (customer share of speaking time), action-item counts and duration "
        "on external/support calls — an ops view of how customer-facing time is spent.\n"
    )
    lines.append("\n" + md_table(results["meeting_hygiene"]))
    lines.append(
        "\n\n---\n*Generated by the Transcript Intelligence pipeline. "
        "See `README.md` to reproduce.*\n"
    )
    return "\n".join(lines)


# --------------------------------------------------------------- dashboard.html
def _stat_tiles(results: dict[str, Any]) -> str:
    sbt = results["sentiment_by_call_type"].set_index("call_type")
    ig = results["incident_graph"]
    churn = results["churn_scores"]
    top_account = churn.iloc[0]["customer_domain"] if not churn.empty else "—"
    tiles = [
        ("100", "calls analyzed", ""),
        ("30 · 27 · 43", "internal · support · external", ""),
        ("12", "themes (from 351 topics)", ""),
        (f"{sbt.loc['support','mean_sentiment_score']:.2f}", "support sentiment (lowest)", "warn"),
        (f"{len(ig['blast_radius'])}", "accounts hit by the outage", "crit"),
        (top_account, "top churn-risk account", "crit"),
    ]
    cells = []
    for value, label, tone in tiles:
        cells.append(
            f'<div class="tile {tone}"><div class="tile-value">{value}</div>'
            f'<div class="tile-label">{label}</div></div>'
        )
    return '<section class="tiles">' + "".join(cells) + "</section>"


def _fig(charts: dict[str, Path], name: str, caption: str) -> str:
    data = _b64(charts[name])
    return (
        f'<figure class="chart"><img alt="{caption}" '
        f'src="data:image/png;base64,{data}"/>'
        f"<figcaption>{caption}</figcaption></figure>"
    )


def _html_table(df: pd.DataFrame, floatfmt: str = "{:.2f}") -> str:
    head = "".join(f"<th>{c}</th>" for c in df.columns)
    body = []
    for _, row in df.iterrows():
        cells = []
        for c in df.columns:
            v = row[c]
            cells.append(f"<td>{floatfmt.format(v) if isinstance(v, float) else v}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'


def build_dashboard(results: dict[str, Any], charts: dict[str, Path]) -> str:
    churn = results["churn_scores"][
        [
            "customer_domain",
            "n_support_cases",
            "total_churn_signals",
            "mean_sentiment_score",
            "risk_score",
        ]
    ].head(10)
    hygiene = results["meeting_hygiene"]
    ig = results["incident_graph"]

    return f"""<div class="viz-root">
{_STYLE}
<header class="masthead">
  <div class="eyebrow">Aegis Cloud · Voice-of-Customer telemetry</div>
  <h1>Transcript Intelligence</h1>
  <p class="lede">100 call transcripts · Feb–May 2026 · categorization, sentiment, and stakeholder insight from one shared pipeline.</p>
</header>

{_stat_tiles(results)}

<section class="block">
  <div class="block-head"><span class="tag">Task 1</span><h2>What are the calls about?</h2></div>
  <p>351 granular topics consolidated into 12 auditable themes by keyword rules, validated against an independent TF-IDF + KMeans clustering pass. Incident response leads — a direct fingerprint of the Detect outage.</p>
  {_fig(charts, "theme_distribution", "Calls per primary theme")}
</section>

<section class="block">
  <div class="block-head"><span class="tag">Task 2</span><h2>How do customers feel — and where?</h2></div>
  <p>Support calls are the most negative (that's the channel working); the risk signal is negativity in renewal calls. Crucially, every call type <strong>ends better than it starts</strong> — negativity gets resolved in-call.</p>
  <div class="grid-2">
    {_fig(charts, "sentiment_by_call_type", "Mean sentiment by call type")}
    {_fig(charts, "arc_by_call_type", "Within-call sentiment recovery")}
    {_fig(charts, "negative_share", "Per-utterance sentiment mix")}
    {_fig(charts, "overall_sentiment_distribution", "Sentiment label mix by call type")}
  </div>
  <div class="callout">
    {_fig(charts, "sentiment_trend", "Weekly sentiment vs. churn-signal volume")}
    <p><strong>The headline.</strong> Customer-base sentiment collapses the week of 2026-03-15 as churn signals spike — the Detect outage — then recovers. One incident moved sentiment across the whole book for two weeks.</p>
  </div>
</section>

<section class="block">
  <div class="block-head"><span class="tag">Task 3</span><h2>Insights for specific stakeholders</h2></div>

  <h3 class="insight">Churn-risk score per account <span class="for">CS / renewals</span></h3>
  <div class="grid-2">
    {_fig(charts, "churn_scores", "Top at-risk accounts")}
    <div>
      <p>A 0–1 score blending churn-signal count, inverse sentiment, negative-utterance share, and open support cases. The top of the list is where retention effort should go this week.</p>
      {_html_table(churn)}
    </div>
  </div>

  <h3 class="insight">Cross-call incident graph <span class="for">eng leads / execs</span></h3>
  <p>{ig['n_internal_calls']} internal war-room / RCA / remediation calls triggered {ig['n_customer_calls']} customer-facing escalations across <strong>{len(ig['blast_radius'])} distinct accounts</strong> — the auditable blast radius of a single incident.</p>
  <div class="chips">{"".join(f'<span class="chip">{d}</span>' for d in ig['blast_radius'])}</div>

  <h3 class="insight">Meeting-efficiency &amp; action-item hygiene <span class="for">sales / ops</span></h3>
  {_html_table(hygiene)}
</section>

<footer class="foot">Generated deterministically by the Transcript Intelligence pipeline · offline, no LLM required.</footer>
</div>
"""


_STYLE = """<style>
.viz-root{
  --accent:#2a78d6; --good:#0ca30c; --warn:#eda100; --crit:#d03b3b;
  --surface:#fcfcfb; --plane:#f4f5f7; --card:#ffffff;
  --ink:#12151b; --ink-2:#4a5160; --muted:#727a8a; --line:#e3e5ea;
  --tag-bg:#e8f0fb;
  background:var(--plane); color:var(--ink);
  font-family:system-ui,-apple-system,"Segoe UI",sans-serif;
  line-height:1.55; padding:clamp(16px,4vw,44px); max-width:1160px; margin:0 auto;
}
@media (prefers-color-scheme:dark){.viz-root{
  --surface:#161a20; --plane:#0e1013; --card:#1b2027;
  --ink:#eef1f5; --ink-2:#b7bfce; --muted:#8b93a3; --line:#2a2f38; --tag-bg:#1c2a3f;
}}
.viz-root[data-theme="dark"]{
  --surface:#161a20; --plane:#0e1013; --card:#1b2027;
  --ink:#eef1f5; --ink-2:#b7bfce; --muted:#8b93a3; --line:#2a2f38; --tag-bg:#1c2a3f;
}
.viz-root[data-theme="light"]{
  --surface:#fcfcfb; --plane:#f4f5f7; --card:#ffffff;
  --ink:#12151b; --ink-2:#4a5160; --muted:#727a8a; --line:#e3e5ea; --tag-bg:#e8f0fb;
}
.viz-root *{box-sizing:border-box}
.eyebrow{font-family:ui-monospace,"SF Mono",Menlo,monospace; font-size:12px;
  letter-spacing:.12em; text-transform:uppercase; color:var(--accent); margin-bottom:8px}
.masthead h1{font-size:clamp(28px,5vw,44px); font-weight:700; margin:0; letter-spacing:-.02em; text-wrap:balance}
.lede{color:var(--ink-2); max-width:65ch; margin:.5rem 0 0}
.masthead{border-bottom:1px solid var(--line); padding-bottom:24px; margin-bottom:28px}
.tiles{display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:12px; margin-bottom:36px}
.tile{background:var(--card); border:1px solid var(--line); border-left:3px solid var(--accent);
  border-radius:8px; padding:14px 16px}
.tile.warn{border-left-color:var(--warn)} .tile.crit{border-left-color:var(--crit)}
.tile-value{font-size:22px; font-weight:700; letter-spacing:-.01em; font-variant-numeric:tabular-nums;
  overflow-wrap:anywhere; line-height:1.15}
.tile-label{font-size:12px; color:var(--muted); margin-top:2px}
.block{background:var(--card); border:1px solid var(--line); border-radius:12px;
  padding:clamp(16px,3vw,28px); margin-bottom:24px}
.block-head{display:flex; align-items:center; gap:12px; margin-bottom:6px}
.block-head h2{font-size:clamp(19px,2.6vw,24px); margin:0; letter-spacing:-.01em}
.tag{font-family:ui-monospace,monospace; font-size:11px; letter-spacing:.08em; text-transform:uppercase;
  color:var(--accent); background:var(--tag-bg); padding:4px 9px; border-radius:999px; white-space:nowrap}
.block>p{color:var(--ink-2); max-width:70ch}
.chart{margin:16px 0 0; background:#fcfcfb; border:1px solid var(--line); border-radius:10px; padding:10px; overflow-x:auto}
.chart img{display:block; width:100%; height:auto; max-width:100%}
.chart figcaption{font-size:12px; color:var(--muted); margin-top:6px; font-family:ui-monospace,monospace}
.grid-2{display:grid; grid-template-columns:repeat(auto-fit,minmax(320px,1fr)); gap:16px; margin-top:8px}
.callout{margin-top:18px; border-top:1px solid var(--line); padding-top:16px}
.callout p{color:var(--ink-2); max-width:70ch}
.insight{display:flex; align-items:baseline; gap:10px; margin:26px 0 4px; font-size:17px}
.insight .for{font-family:ui-monospace,monospace; font-size:11px; color:var(--muted);
  border:1px solid var(--line); padding:2px 8px; border-radius:999px; text-transform:uppercase; letter-spacing:.06em}
.table-wrap{overflow-x:auto; margin-top:12px}
table{border-collapse:collapse; width:100%; font-size:13px}
th,td{text-align:left; padding:7px 12px; border-bottom:1px solid var(--line); white-space:nowrap}
th{font-family:ui-monospace,monospace; font-size:11px; text-transform:uppercase; letter-spacing:.05em; color:var(--muted); font-weight:600}
td{font-variant-numeric:tabular-nums; color:var(--ink-2)}
td:first-child{color:var(--ink); font-weight:500}
.chips{display:flex; flex-wrap:wrap; gap:6px; margin-top:12px}
.chip{font-family:ui-monospace,monospace; font-size:11px; color:var(--ink-2); background:var(--surface);
  border:1px solid var(--line); border-radius:6px; padding:3px 8px}
.foot{color:var(--muted); font-size:12px; text-align:center; margin-top:20px; font-family:ui-monospace,monospace}
</style>"""


def write_reports(results: dict[str, Any], charts: dict[str, Path]) -> dict[str, Path]:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    md_path = REPORTS_DIR / "report.md"
    html_path = REPORTS_DIR / "dashboard.html"
    md_path.write_text(build_markdown(results, charts), encoding="utf-8")
    html_path.write_text(build_dashboard(results, charts), encoding="utf-8")
    return {"report_md": md_path, "dashboard_html": html_path}
