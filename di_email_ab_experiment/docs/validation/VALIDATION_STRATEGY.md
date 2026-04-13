# Validation Strategy

## Design Principle

Validation should explain the data, not repair it silently. Every check should answer one of these questions:

1. Did the pipeline preserve the source correctly?
2. Did the transformation apply the intended business logic correctly?
3. Did the experiment execute closely enough to design for causal interpretation?

## Required Checks by Layer

### Raw

- Sheet presence and column presence.
- Exact row counts and null counts.
- Exact duplicate row counts.
- Enum domain checks.
- Cross-table `part_id` coverage checks.

### Bronze

- Raw-to-bronze row preservation.
- Lineage completeness.
- Deterministic row-hash population.

### Silver

- Type-conversion success rates.
- Explicit duplicate-removal accounting.
- One-row-per-advisor grain validation for the analytical base.
- Experiment chronology checks.
- Campaign-balance diagnostics.
- Source anomaly surfacing, especially no-email open/click activity and pre-experiment enrollment.

### Gold

- KPI numerator/denominator reconciliation.
- Funnel monotonicity review.
- Hypothesis-test input reconciliation.
- Presentation-table traceability back to silver.

## What Not To Do

- Do not replace missing values with business-friendly defaults.
- Do not suppress anomalies because they complicate the storyline.
- Do not coerce the no-email population into a true control group.
- Do not define success using hidden thresholds in code.
