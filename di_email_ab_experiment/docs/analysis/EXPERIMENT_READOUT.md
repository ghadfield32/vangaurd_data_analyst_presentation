# Experiment Readout

## Business Questions

### 1. Does the email an advisor receives affect likelihood to access the enrollment web process?

Primary KPI:
- `started_web_process_flag`: advisor reached the `welcome` page.

Result:
- Email A: 274 / 15,497 = 1.7681%
- Email B: 367 / 21,799 = 1.6836%
- Difference, B minus A: -0.0845 percentage points
- 95% CI: [-0.3578 pp, 0.1811 pp]
- p-value: 0.5360

Interpretation:
- No reliable evidence that Email B increased entry into the enrollment process relative to Email A.

### 2. Does the email an advisor receives affect likelihood to enroll in DI?

Primary KPI:
- `post_experiment_enrollment_flag`: first enrollment date on or after `2020-07-30`.

Result:
- Email A: 6 / 15,497 = 0.0387%
- Email B: 28 / 21,799 = 0.1284%
- Difference, B minus A: 0.0897 percentage points
- 95% CI: [0.0293 pp, 0.1506 pp]
- p-value: 0.0047

Interpretation:
- On the processed A/B population, Email B outperforms Email A on downstream enrollment.
- This should be presented as directional and decision-useful, but not as a fully clean causal claim because the experiment-execution quality is not clean.

## Secondary KPIs

- Open rate:
  - Email A: 50.3130%
  - Email B: 50.5023%
  - p-value: 0.7185

- Click rate:
  - Email A: 24.8048%
  - Email B: 25.4324%
  - p-value: 0.1688

## Core Recommendation

- Use Email B as the provisional preferred version if the business must choose a variant now.
- Pair that recommendation with a clear caveat that the tracking and assignment data contain nontrivial experiment-quality issues.
- Do not use the `Did not receive email` group as the experimental control in the main causal readout.

## Follow-Up Answers

### How true was the execution to the experiment design?

Not fully true to design.

Evidence:
- 2,213 advisors in the `Did not receive email` group still have `open_dt`.
- 1,119 advisors in the `Did not receive email` group still have `click_dt`.
- `call_ct` is severely imbalanced between Email A and Email B; standardized mean difference is 6.0202.
- 54,789 exact duplicate web rows had to be removed.
- 67 advisors were already enrolled before the experiment start.
- 17,500 opens, 10,322 clicks, 3,969 welcome-page visits, and 50 enrollments occur after the stated experiment end date.

### How effective was the experiment design?

Moderately effective for directional learning, weak for strict causal interpretation.

Strengths:
- Two active treatments exist and are analyzable.
- Baseline advisor attributes support balance checks and segmentation.
- The downstream enrollment outcome can be linked at advisor grain.

Weaknesses:
- No clean holdout.
- No explicit send timestamp.
- No pre-defined conversion window in the provided data.
- Web behavior is not cleanly attributable to the experimental emails.
- Eligibility did not fully exclude pre-existing enrollees.

### What should change in the next experiment?

- Store `send_dt` explicitly.
- Keep a real no-email holdout with no open or click instrumentation.
- Separate delivered, bounced, suppressed, and blocked statuses.
- Add campaign attribution fields to web visits.
- Exclude already enrolled advisors from the eligible population.
- Define the observation window in advance, for example 14 or 30 days post-send.
- Run balance checks on the assigned populations before launch.

### What other data would help?

- Email send timestamp and delivery status.
- Campaign or UTM attribution for web traffic.
- Advisor eligibility rules at send time.
- Historical DI interest or prior site behavior specific to this product.
- Any advisor channel touches during the test period outside email.

## Segment Highlights

The strongest practical follow-up cut is to segment by advisor profile rather than treating the full book as homogeneous.

Examples from the current gold layer:
- Highest-balance quartile:
  - Email A enrollment rate: 0.0516%
  - Email B enrollment rate: 0.2018%

- Lowest-tenure quartile:
  - Email A enrollment rate: 0.0512%
  - Email B enrollment rate: 0.2124%

- Highest `fund_ct` bucket:
  - Email A enrollment rate: 0.1156%
  - Email B enrollment rate: 0.0833%
  - Small counts; directional only.

These segment cuts should be used as recommendation inputs, not as causal subgroup claims without additional testing.
