# Stakeholder Notes — Anticipated Questions & Direct Answers

Prepared for the Vanguard FAS 9:30am presentation.
Experiment window: July 30 – August 29, 2020.
Primary A/B population: 37,296 advisors (Email A + Email B only).

---

## Primary Business Questions

### Q: Does the email an advisor receives affect their likelihood to access the DI web enrollment process?

**Answer: No clear difference.**

- Email A: 274 / 15,497 = 1.77%
- Email B: 367 / 21,799 = 1.68%
- Difference (B minus A): -0.08 percentage points
- 95% CI: [-0.36 pp, +0.18 pp]
- p-value: 0.536

We cannot reject the null hypothesis that Email A and Email B perform equally on web process access. The CI straddles zero, and the magnitude of the difference is negligible.

---

### Q: Does the email an advisor receives affect their likelihood to enroll in DI?

**Answer: Yes — Email B is statistically higher on the processed A/B population. The result is decision-useful but should be presented as directional given experiment quality issues.**

- Email A: 6 / 15,497 = 0.039%
- Email B: 28 / 21,799 = 0.128%
- Difference (B minus A): +0.090 percentage points
- 95% CI: [+0.029 pp, +0.151 pp]
- p-value: 0.0047
- Email B enrollment rate is 3.3x Email A

The CI does not include zero. The result is statistically significant at the 5% level. However, the experiment has material quality issues (see below) that prevent a fully clean causal claim.

---

### Q: What do you recommend?

**Short answer:** Prefer Email B if an immediate decision is required. Treat the result as directional, not a clean causal win. Validate in a cleaner follow-up experiment before scaling.

**Decision framework:**
1. **Decision now:** Prefer Email B. It outperforms Email A on the one outcome the business cares most about (enrollment), and it carries no top-of-funnel cost.
2. **Confidence level:** Directional. The call_ct imbalance (SMD = 6.02) and no-email contamination limit how confidently we can attribute the enrollment difference solely to email content.
3. **Operational next step:** Run a cleaner A/B test with the instrumentation fixes listed below before broadly scaling Email B.

---

## All KPIs — Complete Table

| Metric | Email A | Email B | Absolute Diff | p-value | Interpretation |
|---|---|---|---|---|---|
| Open rate | 50.31% | 50.50% | +0.19 pp | 0.719 | No difference |
| Click rate | 24.80% | 25.43% | +0.63 pp | 0.169 | No difference |
| Entered web experience | 1.77% | 1.69% | -0.09 pp | 0.528 | No difference |
| **Started web process (KPI 1)** | **1.77%** | **1.68%** | **-0.08 pp** | **0.536** | **No difference** |
| **Enrolled in DI (KPI 2)** | **0.039%** | **0.128%** | **+0.090 pp** | **0.0047** | **Email B significantly higher** |
| Bounce rate | 0.052% | 0.106% | +0.054 pp | n/a | Low, not a confound |
| Relative uplift (enrollment) | — | 3.32× | — | — | Email B 3.32× Email A enrollment rate |
| NNT (Number Needed to Treat) | — | ~1,114 | — | — | Emails needed per additional enrollment |
| Median days to enrollment | 71 days (n=6) | 37 days (n=28) | -34 days | — | Email B enrollees converted faster |
| Enrollment retention | 100% | 100% | 0 pp | — | All 34 enrollees still enrolled; 0 unenrollments |

The experiment's effect is concentrated entirely at the final enrollment step. Top-of-funnel behavior is indistinguishable between A and B.

---

## Experiment Quality Questions

### Q: How true was the experiment's execution to its design?

**Not fully true.** Key issues found:

1. **Call Count imbalance (most material):** Email A mean call_ct = 0.06, Email B mean call_ct = 2.09. Standardized Mean Difference = 6.02. Rule-of-thumb balance threshold is |SMD| < 0.1. This suggests the two populations differ on at least one baseline behavior dimension, raising the possibility of confounding.

2. **No-email group contamination:** 2,213 advisors assigned to "Did not receive email" have `open_dt` populated; 1,119 have `click_dt` populated. This invalidates the no-email group as a clean holdout. It is not used as a control in the primary analysis.

3. **Post-window events not removed from source data:** 17,500 opens, 10,322 clicks, 3,969 welcome-page visits, and 50 enrollments occur after August 29, 2020. These are not excluded unless a strict measurement window is enforced analytically.

4. **Pre-experiment enrollees present:** 67 advisors were already enrolled in DI before July 30. They are excluded from the primary analysis population.

5. **Duplicate web rows:** 54,789 exact duplicate rows removed from `web_data` during silver-layer deduplication.

---

### Q: How effective was the experiment's design?

**Moderately effective for directional learning; weak for strict causal interpretation.**

Strengths:
- Two active treatment arms allow direct A vs. B comparison.
- Pre-treatment advisor attributes (balance, tenure, fund_ct, etc.) support balance checks and segmentation.
- Enrollment outcome can be linked at advisor grain.

Weaknesses:
- No clean holdout group.
- No explicit send timestamp per advisor — cannot define individual measurement windows.
- No pre-defined conversion window in the data.
- Web behavior not cleanly attributable to the email (no UTM or campaign attribution).
- Eligibility rules did not fully exclude pre-existing enrollees.
- No evidence of a pre-launch balance verification.

---

### Q: How would you redesign the experiment?

Eight specific changes:

1. **Capture exact send timestamp** for every advisor — enables individual measurement windows.
2. **Define a strict measurement window** in advance (e.g., 14 or 30 days post-send).
3. **Validate the eligibility snapshot** at send time — exclude already-enrolled advisors from the outset.
4. **Confirm whether the no-email group is a true holdout** — confirm they received no other marketing contact.
5. **Add delivery / suppression / bounce status** as a first-class field, separate from campaign assignment.
6. **Add UTM or campaign attribution to web traffic** — link site visits to the specific email link clicked.
7. **Track other advisor touches** during the test window (calls, messages, other campaigns).
8. **Run a pre-launch balance check** on assigned populations before the email goes out.

---

### Q: What additional data would help?

1. **Send timestamp per advisor** — currently absent; required to define measurement windows.
2. **Delivery/suppression/opt-out status** — to understand why some advisors are in the "did not receive" group.
3. **Eligibility snapshot at send time** — who was eligible and why.
4. **UTM/campaign-attribution fields on web visits** — to distinguish email-driven traffic from organic traffic.
5. **Prior DI interest or product-specific web history** — to control for pre-existing propensity.
6. **Other advisor channel touches** during the experiment window — calls, other emails, advisor portal events.

---

## Process Questions

### Q: How did you approach the analysis?

The analysis follows a layered data pipeline:

1. **Raw:** Original `raw_data.xlsx` preserved exactly at `data/raw/workbook/`.
2. **Bronze:** Row-level preservation with lineage metadata — no transformations.
3. **Silver:** Type coercion, deduplication (with audit trail), advisor-level analytical base, flag derivation.
4. **Gold:** KPI tables — funnel summary, hypothesis tests, balance diagnostics, data quality findings, segment performance.
5. **dbt:** Semantic SQL layer over silver outputs — staging, intermediate, mart models; 33 tests passing.
6. **BI export:** Gold tables exported as CSV and Parquet for Tableau/Power BI.
7. **Report:** `build_report.py` generates figures and this PowerPoint from the gold tables directly.

---

### Q: How would another analyst reproduce this?

```bash
# From the di_email_ab_experiment/ directory:
uv sync
uv run vanguard-extract-raw
uv run vanguard-build-bronze
uv run vanguard-build-silver
uv run vanguard-build-gold
uv run dbt build --profiles-dir dbt --project-dir dbt
uv run vanguard-export-bi
uv run python outputs/reports/build_report.py
```

All outputs are deterministic. The PIPELINE_GUIDE.md documents observed row counts and dollar sums at each layer for verification.

---

### Q: Why did you not use the "Did not receive email" group as the control?

Three reasons:

1. **Tracked behavior is inconsistent with true non-exposure:** 98.1% of no-email advisors show web-entry activity, and 97.9% hit the welcome page. If they truly did not receive the email, this level of engagement cannot be attributed to the experiment.
2. **2,213 no-email advisors have `open_dt` populated.** This directly contradicts their campaign assignment.
3. **Using a contaminated holdout as a control introduces a different form of bias** than simply comparing A vs. B. The cleaner comparison is the one we can actually control for — the two email arms.

---

### Q: What is your confidence level in the enrollment result?

The p-value is 0.0047 and the 95% CI does not include zero ([+0.029 pp, +0.151 pp]). By conventional statistical criteria, the result is significant.

The caution is not about the statistical test — it is about whether the two populations were truly comparable at baseline. The call_ct imbalance (SMD = 6.02) suggests they may not have been. If Email B was disproportionately sent to advisors who call more frequently, and if calling frequency is correlated with enrollment propensity, then some of the enrollment difference could reflect pre-existing advisor behavior rather than email content.

The right framing: **the enrollment result is real on the observed data and decision-useful, but a clean causal proof requires a better-executed experiment.**

---

## Segment Observations (Descriptive Only)

These segment cuts are descriptive. They should be used as targeting inputs for the next campaign, not as confirmed causal subgroup effects. All segments are defined on **pre-treatment attributes only** — no post-treatment leakage. Email A n=6 enrollees creates instability in some cells (especially Q2 and Q3 where A=0.000% reflects zero enrollees, not a true zero rate).

### AUM Balance Quartile

| Segment | Email A Enrollment | Email B Enrollment | B-A Gap |
|---|---|---|---|
| Balance Q1 (lowest AUM) | 0.052% | 0.110% | +0.059 pp |
| Balance Q2 | 0.000% | 0.129% | +0.129 pp (A n=0; artifact) |
| Balance Q3 | 0.052% | 0.073% | +0.021 pp |
| Balance Q4 (highest AUM) | 0.052% | 0.202% | **+0.150 pp** (largest balance gap) |

### Advisor Tenure Quartile

| Segment | Email A Enrollment | Email B Enrollment | B-A Gap |
|---|---|---|---|
| Tenure Q1 (newest advisors) | 0.051% | 0.212% | **+0.161 pp** (largest gap of any segment) |
| Tenure Q2 | 0.049% | 0.089% | +0.039 pp |
| Tenure Q3 | 0.000% | 0.090% | +0.090 pp (A n=0; artifact) |
| Tenure Q4 (most tenured) | 0.055% | 0.121% | +0.066 pp |

### Gender

| Segment | Email A Enrollment | Email B Enrollment | B-A Gap |
|---|---|---|---|
| Female | 0.024% | 0.135% | +0.111 pp |
| Male | 0.044% | 0.126% | +0.082 pp |
| Unknown | 0.000% | — | — (small n) |

### Logon Count Quartile

| Segment | Email A Enrollment | Email B Enrollment | B-A Gap |
|---|---|---|---|
| Logon Q1 (fewest logins) | 0.085% | 0.120% | +0.035 pp |
| Logon Q2 | 0.017% | 0.118% | +0.101 pp |
| Logon Q3 | 0.000% | 0.168% | +0.168 pp (A n=0; artifact) |
| Logon Q4 (most logins) | 0.078% | 0.110% | +0.031 pp |

### Fund Count Tier

| Segment | Email A Enrollment | Email B Enrollment | B-A Gap |
|---|---|---|---|
| Low fund count | 0.049% | 0.132% | +0.083 pp |
| Medium fund count | 0.000% | 0.129% | +0.129 pp (A n=0; artifact) |
| High fund count | 0.116% | 0.083% | -0.032 pp (A > B, small-n) |

Note: The high fund count reversal (A > B) is based on very small numerators and should not be treated as a real finding.

**Targeting summary:** The two most actionable signals are:
1. **Newest-tenure advisors (Q1):** B = 0.212% vs A = 0.051% — the single largest segment gap
2. **Highest-AUM advisors (Q4):** B = 0.202% vs A = 0.052% — also a large and commercially valuable gap

Both are hypotheses for the next send, not confirmed causal effects. Neither segment had enough enrollees to support a formal subgroup power calculation.

---

## The One Sentence to Have Ready

> "Email B looks better on downstream enrollment, but because the experiment was not executed cleanly enough to support a pure causal claim, I'd recommend Email B directionally and pair that with a cleaner follow-up test."
