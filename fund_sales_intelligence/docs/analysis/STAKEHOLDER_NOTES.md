# Stakeholder Q&A Notes & Analysis Framework

## Executive Summary

This document prepares for follow-up questions and provides depth on key findings from the fund sales intelligence analysis.

---

## Key Assumptions & Data Interpretation

### Market Metrics

- **Market Share = client / opportunity** where opportunity > 0; NULL where opportunity <= 0
- **Opportunity Gap = opportunity - client** (always reported; can be negative for 797 anomaly rows)
- **No imputation or defensive fill-down** — NULL stays NULL, negative gaps reported as-is

### Data Quality Handling

- **39 negative client rows, 786 negative opportunity rows:** Treated as redemptions/refunds; retained as reported
- **797 client > opportunity rows:** Likely reporting-window misalignment; retained; 50 produce market_share_pct >100%
- **3,903 NULL broker names:** Unresolvable decoder match; excluded from broker-grain analysis; included in totals
- **760,487 rows (43.4%) with zero opportunity:** Zero market present; market_share_pct = NULL (correct)
- **1,654,424 rows (94.4%) with zero Firm X client:** Only 5.6% of rows represent Firm X transactions

### Concentration Metrics

**Broker concentration (opportunity):**
- Top 5 brokers = 50.4% of gap ($66.4B / $131.7B)
- Top 10 brokers = 72.7% of gap ($95.7B)
- Top 20 brokers = 82.6% of gap ($108.7B)

**AUM concentration (double-sided risk):**
- Top 5 brokers = 49.7% of Firm X $5.7B AUM ($2.81B)
- Top 10 brokers = 71.1% of AUM ($4.03B)

**Category concentration:**
- Top 5 categories = 47.3% of gap ($62.5B)
- Top 10 categories = 70.2% of gap ($92.5B)

**Geography is NOT concentrated:**
- Top 10 ZIPs = only 5.3% of gap ($7.0B)
- Top 100 ZIPs = 25.5% of gap ($33.6B)

**Territory penetration breadth (coverage risk):**
- 58 of 71 territories (81.7%) below 5% share
- 38 of 71 (53.5%) below 4% share
- Only 13 of 71 (18.3%) at or above 5% share

---

## Questions & Anticipated Follow-Ups

### Product & Offering Questions

**Q: Why is Muni Bonds share so low (0.54%)?**

A: This is a **product gap, not a coverage gap.** Evidence:
- Both IBD (0.64%) and Wirehouse (0.41%) are near-zero
- Appears in near-zero across all major brokers
- Top territory-category gaps are heavily Muni (W03, I19, W18, W23, I15 all Muni-Bonds pairs)

**Diagnosis:** Firm X either (a) has no Muni offering, or (b) has one that is not competitive/available. The $15.5B market opportunity and 0.54% share quantifies the cost of this gap.

---

**Q: We don't have a Foreign Large Growth product; is that why it's 0.00%?**

A: **Likely yes.** Foreign Large Growth has $3.65B opportunity and zero share in **both IBD and Wirehouse channels.** This is a universal product gap, not a broker-specific relationship issue.

However, before assuming: check if product exists under a different category name (e.g., "International Large Growth"). If confirmed absent, the $3.65B gap quantifies the addressable market if developed.

---

**Q: Small Value is 40.9% share; Multi Asset Alloc is 3.32%. Why the disparity?**

A: **Fit + tenure.** Small Value is a core Firm X strength; likely a mature, large product with long broker relationships. Multi Asset Alloc is a $18.4B market with newer/less-penetrated Firm X offering.

This suggests either:
1. Multi Asset Alloc product is newer or less competitive
2. Multi Asset Alloc distribution partnerships are weaker
3. Advisor demand for Multi Asset is different than Small Value

---

### Coverage & Relationship Questions

**Q: We have good relationships with Morgan Stanley and Merrill Lynch. Why are their shares only 3.67% and 3.43%?**

A: **"Good relationships" ≠ "deep share."** Morgan Stanley and Merrill Lynch have $84B and $83.5B in total market opportunity respectively. A 3.6% share at each = $3.02B + $3.01B = $6B in AUM from these two firms alone. The gap ($35B combined) is proportional to market size, not relationship strength.

**The real question:** Are these the right product mix for these brokers, and are we resource-competing with other asset managers at each firm?

---

**Q: Territory I50 has 4 of 11 white-space targets. Should we staff separately for I50?**

A: **Not yet.** I50 as a whole is the *second-worst IBD territory* at 2.02% share ($1.29B gap). The 4 white-space targets ($127M combined) are high-priority shelf placements, but territory I50's broader underperformance suggests a systemic issue: coverage, product mix, or advisor preferences.

**Recommended approach:**
1. Activate the 4 white-space targets in I50 (Barclays, CapFinancial, Northwestern, MML, Robert W. Baird, J.J.B. Hilliard)
2. Simultaneously audit I50's overall share gap; understand if white-space fix + broader I50 strategy work together

---

**Q: Wirehouse is 85 bps behind IBD overall. Should we build a separate Wirehouse team?**

A: **Not based on this data.** Wirehouse actually *outperforms* IBD in:
- Small Value (49.9% vs 34.1%) — Wirehouse +1,589 bps
- Mid-Cap Blend (26.2% vs 18.6%) — Wirehouse +764 bps
- Multi Asset Alloc (4.88% vs 2.60%) — Wirehouse +228 bps

Wirehouse underperforms in Foreign Large Value, Europe Stock, High Yield Bond — all IBD-strength categories.

**The 85 bps gap is a product-mix effect, not a channel-effectiveness issue.**

Recommendation: Analyze why Wirehouse is stronger in Small Value (existing strengths, advisor base) and replicate that success in the IBD-heavy categories where Wirehouse lags.

---

### White-Space & Prioritization Questions

**Q: Is Barclays Capital in I48 really a $0 relationship?**

A: **Per this data, yes.** No Firm X client sales in any category × ZIP combination for Barclays Capital in I48. This is either:
1. Barclays I48 is a new market we haven't penetrated
2. Barclays I48 is a competitor relationship we've ceded
3. Data error (unlikely given pipeline lossless verification)

**Action:** Sales leadership should confirm with account team; if truly $0, it's a straightforward shelf placement opportunity.

---

**Q: Should we prioritize white-space targets (11 targets, $585M) or category gaps (Muni $15.5B)?**

A: **Both, but different work streams:**

**White-space (weeks):** Shelf placement at 11 brokers. No product development. Quick wins.

**Muni Bonds (months):** Assess product + coverage. If product absent, requires development. If present, requires coverage/marketing overhaul. Larger ROI ($155M per 1 pp share gain).

**Recommended parallel execution:** Start white-space activation immediately (sales org). Simultaneously, task product/strategy teams with Muni Bonds assessment.

---

### Data Quality & Limitation Questions

**Q: This is only one quarter. Should we wait for multi-quarter data?**

A: **No.** Single-quarter data reveals structural opportunity (Muni Bonds 0.54%, Foreign Large Growth 0.00%, white-space targets). These won't change month-to-month. What *will* change:
- Seasonal patterns (e.g., Q4 municipal issuance + advisor demand)
- Momentum (is gap closing or widening YoY?)
- Rep-level variation (is individual rep X growing share or stagnating?)

**Use this quarter as the strategic baseline; add multi-quarter for trend/seasonality confidence.**

---

**Q: Why are there 3,903 unresolvable broker names?**

A: The decoder file had 445 unique broker IDs across 6,821 rows. **Just 2 broker IDs in the source data had no decoder match,** resulting in 3,903 rows with NULL broker_name. These rows are included in totals (territory, ZIP, category aggregates) but excluded from broker-grain analysis.

**Impact:** <1% of rows, <0.2% of total AUM. Minimal analytical impact.

---

## Recommended Follow-Up Analyses

### 1. Multi-Quarter Trend (High Priority)

**Why:** Understand if gaps are widening, stagnating, or closing.

**What to analyze:**
- Share trend at territory, broker, category levels over 4+ quarters
- Identify which targets are growing vs. dormant
- Quantify seasonality (e.g., Muni Bonds demand in Q4)

---

### 2. Advisor-Level Deep Dive (Medium Priority)

**Why:** Understand what drives individual rep success.

**Approach:**
- Select one broker (e.g., Morgan Stanley)
- Get advisor-level AUM and market opportunity per rep
- Analyze share variation (e.g., rep X = 8%, rep Y = 2%; why?)
- Identify replicable best practices

---

### 3. Cohort Analysis (Medium Priority)

**Why:** Understand if broker size, geography, or demographics drive share.

**Approach:**
- Bucket brokers by: total AUM, channel (IBD/WH), geography (region)
- Calculate avg share per cohort
- Identify best-performing cohort; model for others

---

### 4. Reason-for-Absence Study (Low Priority, High ROI if completed)

**Why:** Validate whether gaps are product or relationship driven.

**Approach:**
- Interview sales leadership: "Why is Muni Bonds 0.54%?"
- Interview product teams: "Do we have Muni offering? Is it competitive?"
- Document: product roadmap, relationship status at 5 major brokers

---

## Mathematical Corrections & Notes

### Priority 3 Math Correction

**Stated in presentation:** "1pp share gain at top 5 brokers = ~$1.7B AUM"

**Actual calculation:**
- Morgan Stanley: $17.64B market × 1% = $176M
- Merrill Lynch: $17.52B market × 1% = $175M
- Edward Jones: $13.71B market × 1% = $137M
- UBS Financial: $10.12B market × 1% = $101M
- Ameriprise Financial: $10.04B market × 1% = $100M
- **Total: $689M, not $1.7B**

**Error factor:** ~2.5x overestimate. To reach $1.7B incremental AUM would require ~2.5pp share gain at each, not 1pp.

---

## Version History

| Date | Event |
|---|---|
| 2026-04-08 | KPI-first presentation + extended metrics + appendix |

---

**Data Snapshot:** 1,753,349 transactions | 445 brokers | 71 territories | 51 categories | 14,954 ZIPs | Single quarter

**Prepared for:** Vanguard Financial Advisor Services | 2pm interview slot | Q&A follow-up prep
