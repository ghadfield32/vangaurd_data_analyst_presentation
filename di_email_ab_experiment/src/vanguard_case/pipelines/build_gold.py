import argparse
import json
from typing import Any

import pandas as pd

from vanguard_case.analysis.ab_readout import (
    build_segment_performance,
    build_stage_reconciliation,
    run_ab_hypothesis_tests,
    summarize_campaign_funnel,
)
from vanguard_case.config.paths import (
    GOLD_DIR,
    SILVER_DIR,
    VALIDATION_DIR,
    ensure_project_directories,
)
from vanguard_case.io.workbook import write_json
from vanguard_case.validation.kpi_checks import (
    build_quality_findings,
    campaign_balance_diagnostics,
)


def run() -> dict[str, Any]:
    ensure_project_directories()
    advisor_base = pd.read_parquet(SILVER_DIR / "advisor_experiment_base.parquet")
    web_events = pd.read_parquet(SILVER_DIR / "web_events.parquet")

    ab_population = advisor_base.loc[advisor_base["analysis_population_ab_flag"]].copy()
    campaign_funnel_summary = summarize_campaign_funnel(advisor_base)
    campaign_balance = campaign_balance_diagnostics(advisor_base)
    hypothesis_tests = run_ab_hypothesis_tests(advisor_base)
    segment_performance = build_segment_performance(advisor_base)
    quality_findings = build_quality_findings(advisor_base, web_events)

    with (VALIDATION_DIR / "raw_workbook_summary.json").open(encoding="utf-8") as input_file:
        raw_summary = json.load(input_file)
    with (VALIDATION_DIR / "bronze_summary.json").open(encoding="utf-8") as input_file:
        bronze_summary = json.load(input_file)
    with (VALIDATION_DIR / "silver_summary.json").open(encoding="utf-8") as input_file:
        silver_summary = json.load(input_file)

    ab_population.to_parquet(GOLD_DIR / "ab_population.parquet", index=False)
    campaign_funnel_summary.to_parquet(GOLD_DIR / "campaign_funnel_summary.parquet", index=False)
    campaign_balance.to_parquet(GOLD_DIR / "campaign_balance_diagnostics.parquet", index=False)
    hypothesis_tests.to_parquet(GOLD_DIR / "hypothesis_tests.parquet", index=False)
    segment_performance.to_parquet(GOLD_DIR / "segment_performance.parquet", index=False)
    quality_findings.to_parquet(GOLD_DIR / "data_quality_findings.parquet", index=False)

    provisional_summary = {
        "tables": {
            "ab_population": {"row_count": int(len(ab_population))},
            "campaign_funnel_summary": {"row_count": int(len(campaign_funnel_summary))},
            "campaign_balance_diagnostics": {"row_count": int(len(campaign_balance))},
            "hypothesis_tests": {"row_count": int(len(hypothesis_tests))},
            "segment_performance": {"row_count": int(len(segment_performance))},
            "data_quality_findings": {"row_count": int(len(quality_findings))},
        }
    }
    stage_reconciliation = build_stage_reconciliation(
        advisor_base=advisor_base,
        raw_summary=raw_summary,
        bronze_summary=bronze_summary,
        silver_summary=silver_summary,
        gold_summary=provisional_summary,
    )
    stage_reconciliation.to_parquet(GOLD_DIR / "stage_reconciliation.parquet", index=False)

    summary = {
        "tables": {
            "ab_population": {"row_count": int(len(ab_population))},
            "campaign_funnel_summary": {"row_count": int(len(campaign_funnel_summary))},
            "campaign_balance_diagnostics": {"row_count": int(len(campaign_balance))},
            "hypothesis_tests": {"row_count": int(len(hypothesis_tests))},
            "segment_performance": {"row_count": int(len(segment_performance))},
            "data_quality_findings": {"row_count": int(len(quality_findings))},
            "stage_reconciliation": {"row_count": int(len(stage_reconciliation))},
        }
    }
    write_json(summary, VALIDATION_DIR / "gold_summary.json")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Build gold KPI and experiment-readout tables.")
    parser.parse_args()
    summary = run()
    for table_name, table_summary in summary["tables"].items():
        print(f"{table_name}: gold rows={table_summary['row_count']}")


if __name__ == "__main__":
    main()
