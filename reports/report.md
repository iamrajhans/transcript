# Transcript Intelligence — Findings

Analysis of **100 call transcripts** from Aegis Cloud (B2B security SaaS), covering Feb–May 2026. The pipeline derives a `call_type` for every call (**30 internal · 27 support · 43 external**), consolidates 351 raw topics into a 12-theme taxonomy, quantifies sentiment across call types, and surfaces three stakeholder insights. All figures below are regenerated deterministically by `make run`.


## Task 1 — Categorization

**Approach: a hybrid of deterministic rule-mapping (primary) and unsupervised clustering (validation).** The calls already ship 351 human/LLM-authored `topics` — so the problem is not *extracting* themes but *consolidating* them. Each raw topic is mapped by keyword rules onto one of 12 themes (transparent and auditable; see `config.THEME_RULES`), and each call is assigned a primary + secondary theme by vote. Independently, a TF-IDF + KMeans pass over transcript text confirms the taxonomy isn't missing a cluster the data actually contains.


![Calls per theme](charts/theme_distribution.png)


**Calls per primary theme:**

| theme | count |
| --- | --- |
| Incident & Outage Response | 27 |
| Compliance & Reporting | 18 |
| Renewals & Churn Risk | 14 |
| Identity, SSO & SAML | 12 |
| Roadmap & Planning | 7 |
| Backup & Data Protection | 7 |
| Billing | 4 |
| Product Launch (Comply v2) | 4 |
| Competitive | 2 |
| Feature Requests & Gaps | 2 |
| Onboarding & Adoption | 2 |
| Pricing & Commercial | 1 |


*Reading it:* incident/outage response is the single largest theme — a direct consequence of the multi-day Detect pipeline outage that dominates the corpus. Compliance and renewals/churn follow, matching a security vendor's book of business.


**Example calls per theme** (title · type · representative moment):


- **Backup & Data Protection**
  - `support` — *Support Case #6977 - Brightpath Commerce Slow Backup Performance* — “Kendra describes nightly backup jobs taking 4-6 hours, up from under 90 minutes, lasting three weeks with real operational impact on her retail business”
  - `support` — *Support Case #1514 - Meridian Capital Granular Restore Request* — “Sarah confirms that granular file-level restore is not currently supported in Aegis Protect, validating Jason's suspicion”
  - `support` — *Support Case #2638 - Pineridge Systems CloudPrime S3 Backup Connector* — “Yuki reports 403 error on backup jobs despite no IAM permission changes on their end”

- **Billing**
  - `support` — *Support Case #9279 - Summit Trust Billing Inquiry* — “Gregory identifies a 200-seat discrepancy on his January invoice versus his contracted 1,200-seat count”
  - `support` — *Support Case #8179 - Clearwater Medical Overage Charges Dispute* — “Natalie reveals the $4,000+ overage charges were completely unexpected and references lingering frustration from the March outage”
  - `support` — *Support Case #7572 - Brightpath Commerce Invoice Discrepancy* — “Kendra identifies the unexpected data retention overage charge of 2.3 TB on the invoice, expressing surprise given their consistent data footprint”

- **Competitive**
  - `internal` — *Win/Loss Analysis - Q1* — “Kevin reveals 34 closed-lost deals totaling $2.1M ACV in Q1, with SentinelShield appearing 9 times as a named competitor”
  - `internal` — *Competitive Landscape Review* — “Jordan flags SentinelShield appearing more frequently in deal cycles, identified as the most immediate competitive threat in Detect”

- **Compliance & Reporting**
  - `external` — *Aegis / Redwood Clinical - ISO 27001 Preparation* — “Thomas reveals his CISO has been pressuring him about ISO 27001 since January, establishing urgency for the engagement”
  - `internal` — *SOC 2 Audit Preparation - Internal* — “Tyler flags that the hotfix process has been bypassed, with engineers pushing directly to production and backdating documentation — a likely audit finding.”
  - `external` — *Aegis / Stratos Cloud - Audit Preparation* — “Damien describes a painful, fully manual compliance process costing significant engineering time”

- **Feature Requests & Gaps**
  - `external` — *Aegis / Frostbyte AI - Product Feedback* — “Victor identifies the lack of nested role inheritance as the primary pain point, describing the current flat role model as error-prone and difficult to audit.”
  - `support` — *Support Case #8811 - Blackridge Investments Custom Compliance Template* — “Warren praises Comply v2 on-demand reporting, saying his audit team is 'over the moon' about SOC 2 and PCI DSS reports”

- **Identity, SSO & SAML**
  - `internal` — *Identity Team - Q2 Roadmap* — “Sofia flags a clear cluster of support tickets around JIT provisioning and SSO configuration, directly informing Q2 prioritization.”
  - `internal` — *Identity Team - Sprint Retro* — “Sofia raises that the Detect outage directly impacted sprint 22 capacity, causing two tickets to be deprioritized”
  - `internal` — *Product Sync - Identity Roadmap* — “Nina flags that provisioning test environments is a recurring bottleneck causing time loss in QA cycles”

- **Incident & Outage Response**
  - `internal` — *Detect Outage - Remediation Plan Review* — “Brian reveals 112 open support tickets tied to the outage, with ~30 from priority 1 or 2 accounts and several vocal customers”
  - `external` — *Aegis / Meridian Capital - Service Reliability Discussion* — “Suki describes a six-hour monitoring blackout as a serious risk event, noting she had to explain the failure to her CISO during active regulatory audit conversations.”
  - `internal` — *Detect Outage - Customer Impact Assessment* — “Aisha reveals that a customer — not the internal team — flagged the outage at 2 AM, triggering the internal escalation”

- **Onboarding & Adoption**
  - `external` — *Aegis / Brightpath Commerce - Detect Module Deployment* — “Kendra confirms spring peak season deadline in late March, creating urgency for the deployment timeline”
  - `external` — *Aegis / Coastal Living Co - Onboarding Kickoff* — “Vanessa explains a year-long search for a backup solution and why competitors CyberNova and VaultEdge fell short on recovery time objectives”

- **Pricing & Commercial**
  - `external` — *Aegis / Cobalt Software - Q2 Planning* — “Lauren flags the March Detect outage as a major concern, noting her security team was flying blind for six hours”

- **Product Launch (Comply v2)**
  - `internal` — *Comply v2 - Launch Readiness Review* — “Chris flags that the Detect outage pulled two engineers for four days, causing a 5-6 day slip on HIPAA and ISO 27001 report generation”
  - `internal` — *Comply v2 - GA Deployment Plan* — “Nina flagged p99 latency of 22 seconds at 50 concurrent requests, exceeding the 15-second SLO target during load testing”
  - `internal` — *Comply v2 - Adoption Metrics Review* — “Megan shares that 847 unique tenants generated at least one report in two weeks, beating the internal 25% adoption benchmark with ~38-39% adoption”

- **Renewals & Churn Risk**
  - `external` — *Aegis / Atlas Precision - Contract Discussion* — “Wayne raises billing concern — finance team flagged overage charges on two invoices they weren't aware were possible under their current tier”
  - `external` — *Aegis / Quantum Edge - Renewal Concerns* — “Brianna describes the six-hour Aegis Detect outage on March 10-11, citing lost visibility, compliance obligations, and the failure to be proactively notified by Aegis.”
  - `external` — *Aegis / Trailhead Marketplace - Renewal Confirmation* — “Isaac raises the mid-March six-hour Detect outage that left his team blind during a promotional weekend”

- **Roadmap & Planning**
  - `internal` — *Weekly Engineering Standup* — “Mike honestly assessed end-of-March deadline as 60-40, flagging uncertainty around Kafka and redundant node setup rather than sandbagging”
  - `internal` — *Detect Team - Sprint Planning* — “Ananya flags a deeper architectural issue in the event ingestion layer, identifying a single point of failure with no redundancy or circuit breaker.”
  - `internal` — *Detect Team - Sprint Planning* — “Nina identifies two unresolved edge cases in DETECT-219 related to wildcard regex matching on the custom rule engine”


## Task 2 — Sentiment across call types

![Sentiment by call type](charts/sentiment_by_call_type.png)


**Mean call sentiment rises internal→support→external is inverted here:** support calls are the most negative (mean `sentimentScore` **2.94**), internal **3.42**, external **3.71**. *Why it matters:* support is where problems land, so negativity there is expected and healthy — it means the channel is doing its job. The signal to watch is negativity leaking into **external/renewal** calls, where it maps to revenue at risk.


![Per-utterance sentiment mix](charts/negative_share.png)


![Sentiment mix by call type](charts/overall_sentiment_distribution.png)


**Sentiment summary by call type:**

| call_type | n_calls | mean_sentiment_score | mean_sentiment_ordinal | mean_neg_share | mean_sentiment_arc | mean_churn_signals | mean_feature_gaps |
| --- | --- | --- | --- | --- | --- | --- | --- |
| support | 27 | 2.94 | -0.11 | 0.23 | 0.20 | 0.81 | 0.41 |
| internal | 30 | 3.42 | 0.70 | 0.17 | 0.23 | 0.43 | 0.50 |
| external | 43 | 3.71 | 1.05 | 0.14 | 0.28 | 0.60 | 0.58 |


![Within-call sentiment recovery](charts/arc_by_call_type.png)


**Every call type ends better than it starts.** The open→close sentiment arc is positive across the board (support **+0.20**, external **+0.28**), and **82%** of support calls recover. *Interpretation:* the negativity in support calls is **resolved within the call** — resolution quality is good, not a red flag. A support call that stayed negative to the end would be the exception worth auditing.


![Weekly sentiment vs churn signals](charts/sentiment_trend.png)


**The trend line is the headline.** Mean weekly sentiment collapses in the week of **2026-03-15** — exactly when churn-signal volume spikes — then recovers over the following weeks. That trough is the Detect outage. *Who cares:* this is a leading revenue-risk indicator; the outage didn't just create support tickets, it moved the sentiment of the whole customer base for two weeks.


## Task 3 — Additional insights


### 1. Churn-risk score per account *(implemented — for CS / renewals)*

A 0–1 score per external account blending churn-signal count (0.40), inverse mean sentiment (0.25), negative-utterance share (0.20), and open support-case volume (0.15).


![Top at-risk accounts](charts/churn_scores.png)


**Top at-risk accounts:**

| customer_domain | n_calls | n_support_cases | total_churn_signals | mean_sentiment_score | risk_score |
| --- | --- | --- | --- | --- | --- |
| northstarpharma.com | 2 | 0 | 3 | 2.10 | 0.85 |
| ridgelinelogistics.com | 3 | 2 | 3 | 2.63 | 0.82 |
| novaretail.com | 2 | 1 | 3 | 2.45 | 0.81 |
| summittrust.com | 3 | 2 | 3 | 2.87 | 0.77 |
| vantahealth.com | 3 | 2 | 3 | 3.17 | 0.75 |
| cobaltsoftware.com | 2 | 0 | 3 | 2.60 | 0.72 |
| brightpathcommerce.com | 4 | 2 | 3 | 3.25 | 0.71 |
| meridiancapital.com | 3 | 2 | 3 | 3.17 | 0.70 |
| coastalliving.com | 4 | 2 | 3 | 3.52 | 0.69 |
| silverlinebrands.com | 4 | 3 | 2 | 3.38 | 0.62 |


*Action:* the top of this list is where a CS lead should spend the week — these accounts pair explicit churn language with low sentiment.


### 2. Cross-call incident graph *(implemented — for eng leads / execs)*

Linking the incident-tagged calls (unambiguous outage language, excluding the product name *Detect*) shows the blast radius of a single incident: **20 internal** war-room / remediation / RCA calls that triggered **40 customer-facing** escalations across **25 distinct accounts**. *Why it matters:* it converts “there was an outage” into an auditable map of internal response vs. customer fallout — the kind of thing a VP of Engineering wants in a post-incident review.


**Accounts touched by the incident:** atlasprecision.com, axiomlabs.dev, blackridgeinvest.com, bridgeporthealth.com, brightpathcommerce.com, clearwatermed.com, coastalliving.com, cobaltsoftware.com, crestlinewealth.com, forgeindustries.com, helixdata.io, ironcladfinancial.com, ironworkscorp.com, meridiancapital.com, northstarpharma.com, novaretail.com, pinnacleins.com, quantumedge.com, ridgelinelogistics.com, silverlinebrands.com, steelpointmfg.com, stratoscloud.io, summittrust.com, trailheadmkt.com, vantahealth.com


### 3. Feature-gap backlog *(implemented — for PMs)*

Aggregating `feature_gap` key-moments into a ranked backlog with the requesting accounts turns scattered call mentions into a prioritized product signal.


| customer_domain | n_requests | n_calls |
| --- | --- | --- |
| blackridgeinvest.com | 4 | 4 |
| frostbyte.ai | 3 | 2 |
| atlasprecision.com | 2 | 2 |
| summittrust.com | 2 | 2 |
| steelpointmfg.com | 2 | 2 |
| meridiancapital.com | 2 | 2 |
| nimbusplatform.com | 2 | 1 |
| vantahealth.com | 2 | 2 |


### 4. Meeting-efficiency & action-item hygiene *(implemented — for sales/ops)*

Talk-time ratio (customer share of speaking time), action-item counts and duration on external/support calls — an ops view of how customer-facing time is spent.


| call_type | n_calls | mean_talk_ratio_customer | mean_action_items | mean_duration_min |
| --- | --- | --- | --- | --- |
| external | 43 | 0.42 | 3.95 | 37.17 |
| support | 27 | 0.41 | 3.96 | 18.21 |


---
*Generated by the Transcript Intelligence pipeline. See `README.md` to reproduce.*
