# Presentation Speaker Notes -- Direct Indexing Email A/B Readout
**Vanguard FAS -- CDAO**
Experiment window: July 30 -- August 29, 2020
Primary A/B population: 37,296 advisors

Each slide below has two sections:
- **SPEAK** -- verbatim script to say aloud during the presentation.
- **NOTES** -- background detail for answering follow-up questions. Do not read these aloud.

---

## Slide 1 -- Project Context & Assignment Overview (1:30)

### SPEAK (say aloud)

Before I get to the results, a quick orientation. Direct Indexing is a Vanguard investment product that lets financial advisors enroll their clients in a personalized, tax-optimized index strategy. The business wanted to know whether a specific email could accelerate advisor adoption. Two email versions -- A and B -- were sent to roughly 37,000 advisors over a 30-day window in summer 2020. My job was to evaluate which version, if either, worked better.

There are exactly two assignment questions: did the email affect whether advisors started the sign-up process, and did it affect whether they actually enrolled? Everything in the deck traces back to those two questions.

I built this analysis in Python and Tableau -- pandas, scipy, matplotlib, python-pptx, DuckDB, and dbt for automated SQL testing. The case encouraged Python, R, or Tableau, so I used Python for a reproducible pipeline and Tableau for an interactive dashboard. The main Tableau workbook is at `outputs/final_send/campaign_readout/Direct Indexing Email Experiment Readout Dash.twb` -- you can open it directly in Tableau to explore any chart from this deck at whatever depth you want, and the folder also contains the individual balance, hypothesis, funnel, data-quality, and segment workbooks.

With that context, I'll go straight to the headline result.

### NOTES (background for Q&A)

- The team predominantly works in SQL, Tableau, and Python.
- Deliverable: 10-15 minute PowerPoint presentation.
- Gold-layer outputs are also exported for Tableau (CSV) and Power BI (Parquet) consumption -- see Appendix D.
- Tableau dashboards that back up this deck are in `outputs/final_send/campaign_readout/` and can be opened during Q&A for deeper exploration of any visual.
- dbt already runs on DuckDB (`data/gold/vanguard_case.duckdb`) so the SQL semantic layer lives in a proper analytical database -- a future refactor could push more of the pandas transform work into DuckDB SQL directly.
- Appendices A-F are available for deeper questions.

---

## Slide 2 -- Title (10 seconds)

### SPEAK (say aloud)

I'll start with the headline KPI answer.

### NOTES (background for Q&A)

- Single-sentence opener -- do not add any content here; the orientation and roadmap were already covered on Slide 1.
- Road map reference: Slide 3 = answer, Slide 4 = population, Slide 5 = trust, Slide 6 = funnel, Slide 7 = stats, Slide 8 = extras, Slide 9 = recommendation. Appendices A-F available for Q&A depth.
- Keep this under 10 seconds and move to Slide 3.

---

## Slide 3 -- Executive Summary (1:30)

### SPEAK (say aloud)

Email B enrolled advisors at a higher rate than Email A -- 0.128% versus 0.039%. That is about a 0.09 percentage-point lift, and it is unlikely to be random noise. Between the two email versions, there is no real difference in who starts the sign-up process -- it's in who enrolls.

So my recommendation is to use Email B for the next send. The observed difference is strong and statistically clear, with some clear ways to improve this test next time so we can improve our confidence in the result.

Next, I'll show who is actually in the comparison and how I defined the two business KPIs.

### NOTES (background for Q&A)

**Reading tip:** Focus on the top three KPI cards -- Email A rate, Email B rate, and the lift. Then summarize: Email B is higher on enrollment, no difference on web access.

**Breaking down the three key numbers:**
- **+0.09 pp (percentage points):** For every 10,000 advisors, about 9 more would enroll with Email B vs. A. Small in absolute terms, but meaningful at scale.
- **3.32x relative:** Email B's rate is more than triple Email A's. This makes the effect size easier to grasp than the raw percentage points.
- **p = 0.0047:** Less than a 1-in-200 chance this result is random noise. Well below the 0.05 threshold. Two-proportion z-test.

**How I validated the test:**
- Checked group-assignment balance on 6 pre-treatment variables (Slide 5)
- Used a standard two-proportion z-test for each KPI
- 95% CI for enrollment difference = [+0.029, +0.151 pp], entirely above zero
- KPI 1 CI crosses zero -- genuine null result, not underpowered (n = 37,296)

**Why "provisional" is the right word:** the observed difference is real and statistically clear. The call-count imbalance (SMD = 6.02) means I cannot fully separate "the email content caused the lift" from "Email B's group was already more likely to enroll." Business-usable, but causally limited.

**Data verification:** Email A = 6 / 15,497 = 0.0387%. Email B = 28 / 21,799 = 0.1284%. Exact lift = 0.1284 - 0.0387 = 0.0897 pp. Relative = 0.1284 / 0.0387 = 3.32x.

**If asked "Is the effect practically meaningful?":** At 100,000 sends, the observed lift implies about 90 additional DI enrollments (NNT = ~1,114 extra Email B sends per one extra enrollment). The absolute rate is small, but the business impact is meaningful at scale.

---

## Slide 4 -- Experiment Design & Analysis Population (1:15)

### SPEAK (say aloud)

This slide shows who is in the analysis, how I defined the two business KPIs, and the main transformation I made to the data. The raw file included advisors assigned to Email A, Email B, and no email. For the main question, I compare Email A versus Email B. I exclude the no-email group because it's not needed for this comparison -- though it was odd that the no-email advisors had opens, clicks, and web visits, so that is a possible data issue to examine at the source. The two outcomes are simple: did the advisor start the DI sign-up process, and did they actually enroll? Once the analysis population is clear, the next question is how much I should trust the comparison.

**Exposure window: July 30 - August 29, 2020 (30 days). KPI 2 currently counts first enrollments on or after July 30; future tests should pre-lock a response window.**

### NOTES (background for Q&A)

**No-email group deep check (verified from source data):**
- 4,469 total no-email advisors
- 2,213 (49.5%) have email-open timestamps despite being assigned to no-email
- 1,119 (25.0%) have email-click timestamps despite being assigned to no-email
- 4,384 (98.1%) show web activity indistinguishable from email recipients
- This contamination is not a pipeline bug -- it reflects something in the source data. Possible explanations: tracking system captured organic activity, or these advisors received the email through a different channel.
- **Important:** the no-email group does NOT determine the A vs. B winner. For that comparison the holdout is irrelevant. Holdouts matter when the question is "did the email do anything at all vs. baseline" -- a different question than "which email won."

**KPI definitions:**
- KPI 1 (started sign-up process): advisor reached the DI welcome page on or after July 30, 2020.
- KPI 2 (enrolled in DI): advisor's first DI enrollment date falls on or after July 30, 2020.

**Population:** 37,296 advisors in the primary A/B base (15,497 Email A + 21,799 Email B). 2 pre-experiment enrollees excluded from Email A.

**If asked "Could the imbalance be random chance?":** It is possible in theory, but an SMD of 6.02 on one variable while all others are under 0.02 is a striking, unusual pattern. Random chance alone is an unlikely explanation and it should materially lower causal confidence.

**If asked "Why were pre-experiment enrollees in the data?":** The source data included advisors who enrolled before the experiment window. I identified them by checking whether their first DI enrollment date pre-dates July 30, 2020, and excluded them. This is a design issue, not a pipeline error -- documented in Appendix C.

---

## Slide 5 -- Was Execution True to Design? (1:45)

### SPEAK (say aloud)

This slide is about how much I can trust the A versus B comparison. Before the email goes out, the two groups should already look similar on things that might affect enrollment later. I checked six of those: balance, tenure, age, logins, fund count, and call count.

Five of the six pre-email characteristics are well balanced. Call Count is the one exception: Email A averages about 0.06 calls and Email B about 2.09. So Email B is still the stronger observed performer, but I should be careful about claiming the email alone caused the full lift, because Email B's group may have been more enrollment-ready before the test even started.

I also found a measurement-design question: activity continues after the August 29 send window ends. August 29 is clearly the end of the send window, but the response window -- how long after the send I should keep counting activity -- was not locked upfront. I treat that as a measurement-design question, not as evidence the result is wrong: I kept the observed readout as the primary answer and confirmed it with a strict-window sensitivity check capping enrollments at August 29. Under that stricter view, Email B is still about six times higher than Email A, though with only ten enrollments left the p-value rises to just above 0.05 -- direction and relative magnitude hold, statistical power weakens.

With that trust check in mind, here is where the difference actually shows up in the funnel.

### NOTES (background for Q&A)

**Baseline variable definitions (all six measured before the email went out):**
- `balance` (AUM) = total client assets the advisor manages. **Why compare:** advisor size may affect product adoption.
- `tenure` = years in role / in the advisor relationship. **Why compare:** experience may affect openness to new offerings.
- `age` = advisor age. **Why compare:** may correlate with adoption behavior.
- `logon_ct` = number of website logins in the lookback period. **Why compare:** proxy for digital engagement.
- `fund_ct` = number of funds in the advisor's account. **Why compare:** proxy for product breadth / account complexity.
- `call_ct` = number of advisor calls in the lookback period. **Why compare:** proxy for service intensity or engagement propensity.

**Data-definition gap:** the source data treats all six as point-in-time snapshots from the demos sheet. The exact lookback window for the count variables (`call_ct`, `logon_ct`) is NOT documented in the pipeline I inherited (verified against `src/vanguard_case/contracts/workbook_contract.py`). That is itself a data-definition question I would ask the Vanguard team before the next test.

**Why I use SMD (Standardized Mean Difference):** it scales the group-to-group difference by the combined standard deviation, so I can compare variables with different units (dollars, years, counts). The 0.1 threshold comes from Austin (2008) on propensity score matching and is widely accepted. SMD = 6.02 on one variable while all others are under 0.02 is a striking, unusual pattern -- not a random blip.

**Call count context:** Email A mean = 0.057 (most advisors made zero calls). Email B mean = 2.088 -- likely driven by a smaller number of very active callers. Exact ratio is 36.5x. The key question: is call activity a proxy for enrollment propensity? If yes, it confounds the result.

**Measurement-window issue (secondary, not the primary concern):** KPI 2 is computed as `first_enrollment_dt >= 2020-07-30` with no upper cap (verified at `build_silver.py:118`). 17,500 opens, 10,322 clicks, 3,969 web visits, and 50 enrollments are recorded after August 29 in the full advisor base; inside the A/B analysis population only, that is 24 post-window enrollments (5 from Email A, 19 from Email B). August 29 is clearly the end of the SEND window -- what is not clearly defined in the source data is the RESPONSE window (how long after the send activity should still count). I treat that as a measurement-design question, not as bad data.

**Strict-window sensitivity check (computed live from `ab_population.parquet`):**
Capping enrollments at 2020-08-29 23:59:59 gives:
- Email A: **1 / 15,497 = 0.0065%**
- Email B: **9 / 21,799 = 0.0413%**
- Absolute diff = **+0.0348 pp**
- Relative = **~6.4x** (Email B over Email A)
- Test = **Fisher's exact** (small-count regime)
- p-value = **0.0537**

**Interpretation:** direction and relative magnitude HOLD -- Email B is still about six times higher than Email A under the strict window. Statistical power weakens because only 10 total enrollments remain; the p-value rises to just above the conventional 0.05 threshold. That is a small-sample effect, not a reversal of the result.

**The right summary:** "The observed A vs. B direction is robust to the cutoff choice; the statistical strength of the enrollment KPI does depend on including the full uncapped window."

**Call Count as a business insight (separate from its role as a causal limitation):** The gap suggests Email B's group is composed of more actively-engaged advisors. That could be a TARGETING opportunity -- Email B may perform especially well with more call-active advisors, and the next campaign could deliberately lean into that segment (see Appendix B for segment breakdowns). It is a targeting hypothesis, not a clean explanation of the email effect, because the imbalance exists whether or not the email is sent.

**No-email group (secondary, not the primary concern):** 2,213 no-email advisors have open timestamps and 1,119 have click timestamps. This does not affect which email won -- it only affects whether the no-email group could serve as a baseline for "did the email do anything at all." For A vs. B the holdout is irrelevant.

**If asked "Why not just adjust for call count and move on?":** Statistical adjustments after the fact can help a little, but they introduce assumptions and cannot fully recover from a randomization gap. The cleaner answer is to re-randomize -- or stratify on call activity -- so balance is verified before launch, not after. See Appendix F for what that redesign would look like.

**If asked "Is the result invalid because of all this?":** No. Email B still performed better in the observed data, and the strict-window sensitivity check shows the same direction. The call-count imbalance only limits how strongly I can say the email alone caused the lift.

**If asked "Why didn't you just filter after August 29?":** I could do that as a sensitivity check, and I did -- the numbers are in the strict-window sensitivity block above. I did not want to impose an arbitrary cutoff on the primary readout without first confirming that August 29 was supposed to be the response cutoff rather than just the send cutoff. The honest answer is: present the observed result, then show it holds under a strict cap, then flag the window-definition question to the business.

**If asked "So is the test invalid because of Call Count?":** No. The observed A versus B difference is still real and statistically clear. Call Count mainly limits how strongly I can say the email alone caused the lift -- and it may also be a targeting insight about which advisor segment responds best to Email B.

---

## Slide 6 -- Email A vs. Email B Funnel Readout (1:30)

### SPEAK (say aloud)

Here is where the difference actually shows up in the funnel. Opens are basically the same. Clicks are basically the same. Starting the sign-up process is basically the same. The only meaningful separation happens at the final conversion step: DI enrollment. Email B is 0.128%; Email A is 0.039%. That is a 3.3 times difference concentrated at the final step. Email B is not generating more top-of-funnel activity -- it is performing better at the point where the advisor decides to enroll.

Now I'll translate that funnel pattern into the formal answer to the two assignment questions.

### NOTES (background for Q&A)

**Exact rates for reference:**
- Open: A = 50.31%, B = 50.50% (p = 0.719 -- no difference)
- Click: A = 24.80%, B = 25.43% (p = 0.169 -- no difference)
- Entered web: A = 1.77%, B = 1.69% (p = 0.528 -- no difference)
- Started process (KPI 1): A = 1.77%, B = 1.68% (p = 0.536 -- no difference)
- Enrolled (KPI 2): A = 0.039%, B = 0.128% (p = 0.0047 -- significant)

**Funnel pattern interpretation:** If Email B were simply better at generating interest, you would see separation at the top (opens/clicks). Instead, separation only appears at the final conversion. This suggests Email B's content may better address the specific hesitations an advisor has at the enrollment decision point.

**If asked "Why would the difference appear only at the final step?":** One interpretation: Email B may have done a better job resolving the final hesitation that matters at the enrollment decision point. A second interpretation: the call-count imbalance (Email B advisors averaged 2.09 calls vs. 0.06 for Email A) could mean Email B advisors were already more inclined to enroll. I cannot fully separate these with the current data.

**How to read the chart:** Each horizontal bar = one funnel stage. Top = earliest (opens), bottom = latest (enrollment). Yellow-highlighted bottom row = primary outcome (KPI 2).

---

## Slide 7 -- A/B Hypothesis Test Results (1:30)

### SPEAK (say aloud)

Now I'll answer the two assignment questions directly. On sign-up process access, there is no real difference between Email A and Email B. The p-value is 0.54, and the likely range crosses zero, so there is no clear winner. On DI enrollment, Email B is clearly higher. The p-value is 0.0047, the absolute lift is about 0.09 percentage points, and the whole likely range is above zero. So for the observed A versus B comparison, Email B is the stronger performer. After the primary result, there are three secondary findings worth knowing.

### NOTES (background for Q&A)

**Exact verified results:**
- KPI 1 (started web process): p = 0.5360, difference = -0.08 pp (B minus A). CI crosses zero. Genuine null -- sample size is 37,296, so this is not underpowered.
- KPI 2 (enrolled in DI): p = 0.0047, difference = +0.0897 pp. 95% CI = [+0.029, +0.151 pp], entirely above zero. Email B is genuinely higher.
- All other funnel metrics: opens p = 0.719, clicks p = 0.169, web entry p = 0.528 -- none significant.

**Method:** Two-proportion z-test (standard for comparing two independent proportions). No multiple-testing adjustment applied -- there are only 2 primary KPIs and both were pre-specified by the assignment.

**If asked "why not use a more advanced method?":** The sample is large (37k), the test is a simple two-arm comparison, and the outcome is binary. A z-test is the correct and sufficient tool here.

**If asked "Why no multiple-testing adjustment?":** The two primary KPIs were pre-specified by the assignment. Multiple-testing corrections like Bonferroni are most important when running many exploratory tests. With only two pre-specified primary outcomes, the unadjusted p-values are appropriate. Even with Bonferroni applied (threshold = 0.025 for two tests), KPI 2 at p = 0.0047 would still be significant.

**If asked "Is p = 0.0047 convincing?":** Yes -- it clears the conventional 0.05 threshold by more than 10x. The caution is not the p-value; it is the call-count imbalance that limits causal interpretation.

**Left chart:** Likely range (95% CI) for the true rate difference (B minus A). Each dot = point estimate. Each line = confidence interval. Green = significant. Gray = not significant.
**Right table:** Raw rates and p-values for each funnel metric.

---

## Slide 8 -- What Else We Found (1:15)

### SPEAK (say aloud)

Three extra findings worth knowing -- none of them change the primary recommendation.

First, speed: Email B enrollees converted faster -- a median of 37 days compared to 71 days for Email A. I treat that as directional only, because Email A has just six enrollees -- too small for strong conclusions.

Second, retention: all 34 advisors who enrolled during the test are still enrolled in the data I received -- zero unenrollments. People who enrolled stayed.

Third, delivery: bounce rates are under 0.12% for both versions, so emails failing to reach advisors is not explaining any of the difference.

Putting that together, here is the decision I would make.

### NOTES (background for Q&A)

**Time to enrollment:** Measured from experiment start (July 30), not individual send dates (no per-advisor send timestamps). Email A median = 71 days (n=6), Email B median = 37 days (n=28). Email A mean = 65 days, Email B mean = 50 days. The n=6 for Email A makes this directional only.

**Retention:** 34 of 34 post-experiment enrollees still enrolled. Point-in-time snapshot, not a live feed.

**Bounce:** Email A = 8/15,497 (0.052%), Email B = 23/21,799 (0.106%). Both negligible -- not a confound.

**NNT (Number Needed to Treat):** ~1,114. For every 1,114 additional Email B sends vs. Email A, one extra enrollment. At 100,000 sends, switching A to B projects ~90 additional enrollments. Details in Appendix E.

**If asked "How did you measure time to enroll?":** From experiment start (July 30, 2020), not individual send dates -- per-advisor send timestamps are not in the source data. This is documented in Appendix E.

**If asked "Is retention a long-term number or a snapshot?":** It is a point-in-time snapshot -- enrollment status at the time I received the data. It is not a live feed and does not track unenrollments after the data cutoff.

**If asked "Would you still use Email B if this were a real launch decision?":** Yes. The enrollment advantage is real in the observed data, the retention signal is strong, and there is no top-of-funnel cost. I would use Email B for the next send while immediately running a cleaner, properly randomized validation experiment.

---

## Slide 9 -- Recommendation (1:30)

### SPEAK (say aloud)

Here is the decision. If the business needs to choose now, choose Email B. It performs about 3.3 times better on the outcome that matters most -- enrollment -- and there is no penalty at any earlier funnel step. Open rates, click rates, and sign-up process starts are essentially identical, and all 34 enrolled advisors are still enrolled.

The main limitation is how confidently I can say the email alone caused that lift. The call-count imbalance means some of Email B's advantage may reflect who ended up in the group, not just the email content. So the right next step is to validate Email B in a cleaner follow-up experiment. The top fixes are in Appendix A, and the deeper design ideas are in Appendix F.

### NOTES (background for Q&A)

**Anchor sentence:** Email B is the stronger performer in the observed A versus B comparison, and it is the right business choice for the next send. The main limitation is how confidently I can say the email alone caused that lift.

**If asked "why not just declare Email B the winner?":** The call-count imbalance is too large to ignore for a causal claim. If more active callers are also more likely to enroll, some of Email B's advantage could reflect who was in the group rather than what the email said. That is a limit on the causal claim, not a reason to doubt the observed difference. A cleaner re-test would resolve it.

**If asked "what would the re-test look like?":** See Appendix A. Top 3 fixes: (1) capture the exact send time per advisor and lock a response window, (2) check pre-treatment balance -- especially call count -- before launch and either re-randomize or stratify if needed, (3) decide upfront whether a no-email holdout is actually needed for the business question.

**Three columns:** Left = what to decide now. Center = how confident to be. Right = what to do next.

---

## Appendix A -- Next Experiment Design

### SPEAK (say aloud)

If I had to improve the next version of this experiment, I would start with three things. First, capture the exact time each advisor received the email so I can define a clean response window. Second, check pre-treatment balance before launch -- especially on call count -- and either re-randomize or stratify the groups if one side is clearly more call-heavy. Third, decide whether the business really needs a no-email holdout. If the question is simply which email wins, a clean two-arm A versus B test is enough. If the business wants baseline lift versus no email, then the holdout has to be truly unexposed.

### NOTES (background for Q&A)

- Additional fixes beyond the top three: add UTM tracking tags on web links, verify eligibility at send time, add delivery/suppression status fields.
- Key business question to ask: What produced the large call-history difference between A and B? Was this a randomization failure or a known assignment rule?
- Was web_data supposed to represent all DI traffic or only campaign-attributed traffic?
- What rules defined eligibility, and why were some already-enrolled advisors present?

**If asked "How would you fix the Call Count issue?":** Two options. Option one: re-randomize until the two groups balance on call count (and all other baseline variables). Option two: stratify the randomization on call activity -- split advisors into call-heavy and call-light buckets first, then randomize within each bucket. Either way, both email groups end up with similar call-history profiles before launch.

**If asked "What would that change for the experiment?":** It would remove the biggest causal-confounding risk. Any enrollment difference between A and B could then be attributed to the email itself rather than to pre-existing advisor behavior -- which is exactly what the current result cannot cleanly claim.

**If asked "What does locking the response window change?":** It makes the conversion denominator unambiguous. Right now the outcome window has no upper cap, so a very late enrollee still counts. A locked window -- say, 30 days after the send -- would eliminate that ambiguity and allow a fair sensitivity analysis at 14 days vs. 30 days.

**If asked "What does fixing the holdout change?":** It lets the business answer a different question: did sending an email do anything at all versus baseline? For "which email won", the holdout is not needed. Holdouts matter only when the question is "email vs. no email", not "A vs. B".

**If asked "What would adding UTM tracking change?":** It closes the gap between email click and web visit. Right now I infer that a web visit was campaign-driven based on timing and advisor identity. UTM tags would make the link explicit and remove attribution ambiguity.

**If asked "What would adding delivery/suppression status change?":** It would separate "the advisor never saw the email" (bounced, blocked, unsubscribed) from "the advisor saw it and did nothing". That distinction matters for interpreting null results.

**If asked "Why not push harder on holdout integrity?":** For the A vs. B winner question, the holdout is not needed. A clean two-arm randomized test answers "which email won" without a no-email group. Holdouts matter when the question is "did the email do anything at all vs. baseline" -- a different question than "A vs. B".

---

## Appendix B -- Segment Performance

### SPEAK (say aloud)

These breakdowns are useful for opportunity spotting and future targeting, not for changing the main A versus B conclusion. All three cuts -- AUM balance, advisor tenure, and gender -- are defined on advisor characteristics from before the email was sent, so the segmentation is not contaminated by the outcome. Two patterns stand out as starting hypotheses for the next campaign: highest-AUM advisors show an Email B advantage of +0.150 percentage points, and newest-tenure advisors show +0.161 percentage points. I would treat both as targeting ideas, not as proven subgroup effects.

### NOTES (background for Q&A)

**AUM = Assets Under Management** -- the total client assets the advisor manages. Here I use it as a proxy for advisor size and product opportunity. AUM quartiles (Q1 = smallest book, Q4 = largest book) are computed on the pre-treatment `balance` field from the demos sheet.

- Email A had only 6 total enrollees -- some segment cells show zero for Email A. That is a small-sample artifact, not a true zero.
- All segments use pre-treatment attributes only (no data leakage).
- Use these as starting hypotheses for the next campaign, not confirmed effects.
- Largest targeting signals: tenure Q1 (+0.161 pp), balance Q4 (+0.150 pp).

**If asked "Why these three cuts specifically?":** Balance quartile captures advisor size, tenure captures experience, and gender is a simple demographic cut. All three are available on the demos sheet and are not affected by the outcome (no leakage).

---

## Appendix C -- Data Quality Detail

### SPEAK (say aloud)

I built the pipeline so every important filter is explicit and justified. The chart shows all ten data-quality findings in two groups. Red bars are execution issues, like activity after the end date or no-email advisors with open and click timestamps. These are tracking problems an operations team could fix before the next campaign. Blue bars are design issues, like pre-experiment enrollees in the source data. Every finding is surfaced and documented, and any exclusions from the main A versus B population are deliberate and traceable.

### NOTES (background for Q&A)

**Execution issues:** 17,500 opens after Aug 29, 10,322 clicks after Aug 29, 3,969 web visits after Aug 29, 2,213 no-email with open_dt, 1,119 no-email with click_dt, 50 enrollments after Aug 29.

**Design issues:** 67 pre-experiment enrollees, 233 web events missing page, 2 clicked without open, 19 bounced + opened.

Red = ops team can fix. Blue = needs upfront planning next time.

**Design principle:** every row that enters the pipeline is tracked. Exclusions from the primary A/B population are explicit and auditable. If a row is removed at any layer, the reason and the count are logged in the data-quality findings table.

---

## Appendix D -- Reproducibility

### SPEAK (say aloud)

The analysis is fully reproducible. Another analyst can rerun the entire pipeline using these six commands. The environment sets itself up automatically. The data flows through Bronze (raw), Silver (clean), and Gold (analysis-ready) layers before the dbt semantic layer runs 33 automated tests -- all 33 pass. Full documentation is in PIPELINE_GUIDE.md.

### NOTES (background for Q&A)

- If asked "how do you know the numbers are right?": the 33 dbt tests, row-count reconciliation at each layer, and the deterministic pipeline all confirm it.
- Tools: Python (pandas, scipy, matplotlib, python-pptx), dbt for SQL tests, uv for environment management.
- Gold outputs are also exported for Tableau (CSV) and Power BI (Parquet) -- see Step 5.
- Medallion architecture: Bronze = raw rows + lineage metadata; Silver = typed, deduped, advisor base; Gold = KPI tables, hypothesis tests, segment performance, QA summaries.

**If asked "Could another analyst reproduce this without Tableau?":** Yes. The full pipeline generates all figures, statistics, and the PowerPoint deck from Python and dbt alone. Tableau exports exist as a convenience for exploration, but the deck does not depend on Tableau to reproduce the core results.

**If asked "How long does the full pipeline take?":** Each step runs in seconds on a standard machine. The entire pipeline (all six commands) completes in under two minutes.

---

## Appendix F -- What I'd Do Next to Strengthen the Experiment

### SPEAK (say aloud)

If I had more time, I would do four things next. First, I would strengthen the test design by re-randomizing, checking balance before launch, and locking the response window in advance. Second, I would bring in richer advisor-behavior data -- especially what those calls were actually about, prior DI interest, and clearer campaign tracking on web visits. Third, I would run a few practical checks -- for example, looking at a strict 14-day or 30-day response window, and testing whether the result still holds if I reduce the influence of the highest-call advisors. And fourth, I would use the segment findings as targeting ideas for the next campaign, not as proven subgroup effects.

### NOTES (background for Q&A)

**One-sentence version:** "If I had more time, I would strengthen the test design, bring in richer advisor-behavior data, run a few practical checks, and retest Email B in a cleaner experiment."

**TEST DESIGN DETAIL:** The call-count imbalance is the main thing I would fix. The simplest fix is to re-randomize until the groups balance on call activity. A slightly more robust fix is stratified randomization -- split advisors into call-heavy and call-light buckets first, then randomize within each bucket. Either way, both email groups start with similar call-history profiles.

**RICHER DATA DETAIL:** The most valuable addition is call disposition -- what those calls were actually about. If the calls were unrelated to DI, then call count is a weaker confounder than it looks. If the calls were DI-related, it means Email B advisors were already further down the funnel, which would explain some of the lift. UTM tags on web links would close the attribution gap between an email click and a web visit, so I would not have to infer which visits were campaign-driven.

**PRACTICAL CHECKS DETAIL:** A 14-day and 30-day response-window view would test whether the Email B advantage is concentrated early or spread over time. A sensitivity check would re-run the analysis after down-weighting or excluding the heaviest-call advisors to see if Email B still wins. A clean Aug-29-capped re-run would confirm the result does not depend on counting late enrollments.

**Business framing:** Email B is the right choice now. The goal of the follow-up is to confirm that choice cleanly, not to start over with no point of view.

**If asked "What would you do first?":** Lock the response window and fix the call-balance issue before launch. Both are upfront fixes, not after-the-fact corrections.

**If asked "What extra data would matter most?":** Call disposition data -- what those calls were actually about. It is the single piece of information that would most change how confidently I could interpret the result.

**If asked "Would you still retest Email B?":** Yes. The goal is to confirm the observed winner cleanly, not to start over with no point of view.

**If asked "Why not just use more complex modeling on the current data?":** I can, but a better-designed experiment is usually more valuable than a more complex fix after the fact. Statistical adjustments introduce assumptions and cannot fully recover from a randomization gap -- a clean re-randomized experiment can.

**If asked "How long would the follow-up experiment take?":** The same 30-day exposure window would work. The difference is that I would lock the outcome window in advance (e.g., 30 days after the last send) and verify balance before launch, not after.

**If asked "What would change your recommendation away from Email B?":** If a clean re-test showed Email A performing equal or better, or if call-disposition data revealed the call-count imbalance fully explained the gap. Neither is likely given the current result, but both are the right checks to run.

**If asked "Why down-weight heavy callers instead of excluding them?":** Excluding throws away real data. Down-weighting keeps those advisors in the analysis but reduces how much they pull the average -- a gentler sensitivity check.

---

## Appendix E -- Secondary KPI Definitions & Calculations

### SPEAK (say aloud)

This appendix shows how secondary metrics were calculated. Time to enrollment is from experiment start, not individual send dates -- per-advisor send timestamps are not in the data. All 34 enrollees are still enrolled. NNT is about 1,114 -- for every 1,114 additional Email B sends, one additional enrollment. At 100,000 sends, that is about 90 extra enrollments.

### NOTES (background for Q&A)

- Time to enrollment: Email A median = 71 days (n=6), Email B median = 37 days (n=28). Email A mean = 65 days, Email B mean = 50 days.
- Retention: 34/34 = 100%. Snapshot, not live feed.
- Bounce: A = 0.052%, B = 0.106%. Both negligible.
- NNT = 1 / 0.000897 = ~1,114. These metrics add business context but do not drive the primary decision.

---

## KPI Reference Card

| Metric | Email A | Email B | Diff | p-value |
|---|---|---|---|---|
| Open rate | 50.31% | 50.50% | +0.19 pp | 0.719 -- no difference |
| Click rate | 24.80% | 25.43% | +0.63 pp | 0.169 -- no difference |
| **Started sign-up (KPI 1)** | **1.77%** | **1.68%** | **-0.08 pp** | **0.536 -- no difference** |
| **Enrolled in DI (KPI 2)** | **0.039%** | **0.128%** | **+0.09 pp** | **0.0047 -- significant** |
| Bounce rate | 0.052% | 0.106% | -- | Low; not a confound |
| NNT | -- | ~1,114 | -- | Emails per extra enrollment |
| Median days to enroll | 71 days (n=6) | 37 days (n=28) | -34 days | Directional only |
| Retention | 100% | 100% | 0 pp | Snapshot; 0 unenrollments |

---

## Term Translation Guide

| Technical term | Say instead |
|---|---|
| p-value < 0.05 | "unlikely to be random noise" |
| cannot reject the null | "there is no real difference" |
| 95% CI | "the likely range for the true difference" |
| CI stays above zero | "Email B is genuinely higher, not just noise" |
| SMD | "balance gap" -- Standardized Mean Difference |
| AUM | "total client assets the advisor manages" |
| NNT | "extra emails per one extra enrollment" |
| contaminated holdout | "the no-email group is not a clean control" |
| post-window events | "activity recorded after the official end date" |
| directional | "useful but too small a sample for strong conclusions" |
| provisional | "business-usable now, causally limited" |

---

## Timing Guide (10-15 minutes total)

| Slide | Target time |
|---|---|
| 1 -- Project Context | 1:30 |
| 2 -- Title | 0:20 |
| 3 -- Executive Summary | 1:30 |
| 4 -- Experiment Design | 1:15 |
| 5 -- Execution Quality | 1:45 |
| 6 -- Funnel Readout | 1:30 |
| 7 -- Hypothesis Tests | 1:30 |
| 8 -- What Else We Found | 1:15 |
| 9 -- Recommendation | 1:30 |
| **Total (main deck)** | **~12:05** |
| Appendices | Only if asked |

---

## One-Sentence Test (per slide)

If interrupted, you should be able to say:

- **Slide 1:** This is what the experiment is, who was in it, and the two questions I am answering.
- **Slide 2:** Go straight to the headline answer.
- **Slide 3:** Email B is higher on enrollment, but not on web-process access.
- **Slide 4:** My main comparison is Email A vs. Email B; the no-email group is not a clean control.
- **Slide 5:** Five of six pre-treatment characteristics are balanced; call count is the one big exception -- a causal-certainty limit, not a validity failure.
- **Slide 6:** The difference appears only at the final conversion step.
- **Slide 7:** Email B is statistically higher on enrollment, not on web-process access.
- **Slide 8:** There are useful extra signals, but they are secondary.
- **Slide 9:** Choose Email B -- business-usable now, validate causally in a cleaner follow-up.
