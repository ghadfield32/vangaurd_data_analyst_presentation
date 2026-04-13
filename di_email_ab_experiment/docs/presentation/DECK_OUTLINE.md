# Deck Outline -- Direct Indexing Email A/B Readout

15 slides total: 9 main + 6 appendix. Numbered from Slide 1. Slides are 0-indexed in Python (prs.slides[0] = Slide 1).

---

## Slide 1 -- Project Context & Assignment Overview

What Direct Indexing is, why the experiment was run, the two assignment KPIs, experiment population summary, tools used, and a slide-by-slide road map for the audience.

Left column: DI product description, business question, experiment window (July 30 -- August 29, 2020), group sizes (Email A: 15,497 / Email B: 21,799 / No-email: 4,469), tools and deliverable.
Right column: The two KPI definitions and what each subsequent slide covers.

---

## Slide 2 -- Title

Full-bleed navy background. Deck title, subtitle, presenter, date.

---

## Slide 3 -- Executive Summary

Headline KPI answer before any methodology. Six KPI cards: Email A enrollment rate (0.039%), Email B enrollment rate (0.128%), absolute lift (+0.09 pp), p-value (0.0047), relative uplift (3.32x), 100% retention point-in-time snapshot.

Takeaway: Email B is directionally better on the outcome that matters; result is provisional due to experiment-quality issues.

---

## Slide 4 -- Experiment Design & Analysis Population

Experiment date range, how advisors were assigned, primary A/B population definition (Email A and Email B only, pre-experiment enrollees excluded), why the no-email group is excluded (contamination: 2,213 no-email advisors have open timestamps, 1,119 have click timestamps, 98.1% show indistinguishable web activity). KPI 1 and KPI 2 definitions.

---

## Slide 5 -- Was Execution True to Design?

Balance diagnostic chart: horizontal SMD chart across 6 pre-treatment variables. Call Count is the only material imbalance (SMD = 6.02 vs. 0.1 threshold from Austin 2008 -- 60x the acceptable limit). All other covariates (AUM, tenure, age, logon count, fund count) are well within balance (SMD < 0.02).

Three execution issues documented: call-history imbalance, post-window activity (17,500 opens / 10,322 clicks / 50 enrollments after Aug 29), no-email contamination.

---

## Slide 6 -- Email A vs. B Funnel Readout

Grouped horizontal bar chart: all 5 funnel stages for Email A and Email B.

Rates:
- Open: A = 50.31%, B = 50.50% (p = 0.719)
- Click: A = 24.80%, B = 25.43% (p = 0.169)
- Entered web experience: A = 1.77%, B = 1.69% (p = 0.528)
- Started sign-up (KPI 1): A = 1.77%, B = 1.68% (p = 0.536)
- Enrolled in DI (KPI 2): A = 0.039%, B = 0.128% (p = 0.0047)

Separation appears only at the final enrollment step. Yellow highlight on KPI 2 row.

---

## Slide 7 -- A/B Hypothesis Test Results

Forest plot (left): 95% CI for rate difference (B minus A) across all 5 funnel metrics. Green dot = significant; gray = not significant.

Rate table (right): raw rates and p-values for each metric.

Direct answers to the two assignment questions:
- KPI 1 (started sign-up): no real difference (p = 0.536, CI crosses zero).
- KPI 2 (enrolled in DI): Email B is genuinely higher (p = 0.0047, 95% CI = [+0.029, +0.151 pp], entirely above zero).

---

## Slide 8 -- What Else We Found

Three secondary business insights (not the primary recommendation drivers):

- SPEED: Median time to enrollment -- Email B: 37 days, Email A: 71 days. Directional only (Email A n=6).
- STICKINESS: 34 of 34 post-experiment enrollees still enrolled at time of data receipt. 100% retention (point-in-time snapshot).
- DELIVERY: Bounce rates -- Email A: 0.052%, Email B: 0.106%. Both negligible; not a confound.

NNT context: ~1,114 additional Email B sends per one extra enrollment.

---

## Slide 9 -- Recommendation

Three-column layout: Decision / Confidence / Next Step.

- Decision: Choose Email B provisionally.
- Confidence: Result is real in the data and unlikely to be noise, but not causally clean due to call-history imbalance.
- Next Step: Validate Email B in a cleaner follow-up experiment. Top 3 fixes in Appendix A.

---

## Appendix A (Slide 10) -- Next Experiment Design

Instrumentation fixes: capture per-advisor send timestamps, define measurement window in advance, confirm no-email group truly received no marketing contact.

Additional improvements: add UTM tracking on web links, verify eligibility at send time, add delivery/suppression status fields.

Key business questions to answer before the next run: what caused the call-history randomization failure, what does the no-email group represent.

---

## Appendix B (Slide 11) -- Segment Performance

Three-panel figure: AUM balance quartile (Q1-Q4), advisor tenure quartile (Q1-Q4), gender.

All segments use pre-treatment attributes only (no data leakage). Strongest targeting signals: tenure Q1 (+0.161 pp B-A gap), balance Q4 (+0.150 pp B-A gap).

Email A had only 6 total enrollees -- some cells show zero for Email A. Treat as targeting hypotheses for the next send, not confirmed effects.

---

## Appendix C (Slide 12) -- Data Quality Detail

Bar chart of all 10 data quality findings in two categories:

Execution issues (red) -- fixable by operations before next campaign:
- 17,500 opens after Aug 29 end date
- 10,322 clicks after Aug 29
- 3,969 web visits after Aug 29
- 2,213 no-email advisors with open timestamps
- 1,119 no-email advisors with click timestamps
- 50 enrollments after Aug 29

Design issues (blue) -- require upfront planning:
- 67 pre-experiment enrollees
- 233 web events missing page field
- 2 advisors clicked without opening
- 19 advisors bounced and opened

Nothing was silently dropped or patched.

---

## Appendix D (Slide 13) -- Reproducibility

6-step pipeline command sequence. Bronze, Silver, and Gold layers are shown as one combined Medallion layer step (step 3), with each layer described inline. All commands verified to run cleanly. 33 automated dbt tests all passing. Full documentation in PIPELINE_GUIDE.md.

Gold-layer outputs are also exported for Tableau (CSV) and Power BI (Parquet) consumption via `uv run vanguard-export-bi` (step 5).

Key terms include: Medallion architecture, dbt, uv, BI.

---

## Appendix E (Slide 14) -- Secondary KPI Definitions & Calculations

---

## Appendix F (Slide 15) -- What I'd Do Next to Strengthen the Experiment

Four-bucket layout addressing the most common future-looking interview question: "What would you do next?"

**1. Strengthen Causal Validity:** Re-randomize and verify balance before launch; use a true clean holdout; lock the measurement window before seeing outcomes; capture per-advisor send timestamps (currently missing); confirm no-email group truly received no marketing contact.

**2. Bring In Richer Behavior Data:** Prior DI web activity or expressed interest; call disposition data (not just raw call counts); other advisor touches during the campaign window; delivery/suppression status for every send; UTM/campaign attribution on all web links.

**3. Run Robustness Checks:** Covariate-adjusted model using pre-treatment variables; sensitivity analysis on call-count imbalance; windowed conversion views (14-day and 30-day); segment-specific retests for top signals (tenure Q1, AUM Q4); pre-register primary KPIs upfront.

**4. Business Next Steps:** Use Email B provisionally for the next send; retest in a cleaner properly randomized experiment; use segment findings as targeting hypotheses only; prioritize highest-AUM / newest-tenure advisors for follow-up.

Quick spoken summary: "If I had more time, I'd strengthen the causal design, bring in richer advisor-behavior data, run robustness checks, and retest Email B in a cleaner experiment."

Key terms: Causal validity = whether the email alone caused the difference; Robustness check = does the result hold under different reasonable assumptions; UTM = tracking tags on web links identifying the campaign source.

Time to enrollment: measured from experiment start (July 30, 2020), not individual send dates (no per-advisor send timestamps in source data). Email A median = 71 days (n=6), Email B median = 37 days (n=28).

Retention: 34/34 = 100%. Point-in-time snapshot.

Bounce: Email A = 8/15,497 (0.052%), Email B = 23/21,799 (0.106%). Both negligible.

NNT = 1 / 0.000897 = ~1,114. At 100,000 sends, switching A to B projects ~90 additional enrollments.
