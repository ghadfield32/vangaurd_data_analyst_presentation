from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class SheetContract:
    required_columns: tuple[str, ...]
    datetime_columns: tuple[str, ...] = ()
    numeric_columns: tuple[str, ...] = ()
    enum_columns: dict[str, tuple[object, ...]] = field(default_factory=dict)
    primary_key: tuple[str, ...] | None = None


EXPERIMENT_START_DT = datetime(2020, 7, 30)
EXPERIMENT_END_DT = datetime(2020, 8, 29, 23, 59, 59)

EMAIL_GROUP_LABELS = {
    0: "Email A",
    1: "Email B",
    2: "Did not receive email",
}

GENDER_LABELS = {
    0: "Male",
    1: "Female",
    2: "Unknown",
}

BASELINE_BALANCE_METRICS = (
    "fund_ct",
    "logon_ct",
    "call_ct",
    "balance",
    "tenure",
    "age",
)

FUNNEL_METRICS = (
    "opened_email_flag",
    "clicked_email_flag",
    "entered_web_experience_flag",
    "started_web_process_flag",
    "post_experiment_enrollment_flag",
)

WORKBOOK_SHEET_CONTRACTS: dict[str, SheetContract] = {
    "demos": SheetContract(
        required_columns=(
            "part_id",
            "fund_ct",
            "logon_ct",
            "call_ct",
            "balance",
            "tenure",
            "age",
            "gender",
            "campaign",
            "click_dt",
            "bounce_dt",
            "open_dt",
        ),
        datetime_columns=("click_dt", "bounce_dt", "open_dt"),
        numeric_columns=BASELINE_BALANCE_METRICS,
        enum_columns={
            "gender": (0, 1, 2),
            "campaign": (0, 1, 2),
        },
        primary_key=("part_id",),
    ),
    "web_data": SheetContract(
        required_columns=(
            "part_id",
            "web_session_id",
            "hit_dt",
            "page",
        ),
        datetime_columns=("hit_dt",),
    ),
    "enroll_data": SheetContract(
        required_columns=(
            "part_id",
            "curr_enrll_fl",
            "unenrll_fl",
            "curr_enrll_status",
            "enrll_dt",
            "unenrll_dt",
        ),
        datetime_columns=("enrll_dt", "unenrll_dt"),
        enum_columns={
            "curr_enrll_fl": (0, 1),
            "unenrll_fl": (0, 1),
        },
    ),
}
