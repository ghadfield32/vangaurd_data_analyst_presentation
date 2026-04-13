from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]

DATA_DIR = REPO_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
RAW_WORKBOOK_DIR = RAW_DIR / "workbook"
RAW_EXTRACTED_DIR = RAW_DIR / "extracted"
BRONZE_DIR = DATA_DIR / "bronze"
SILVER_DIR = DATA_DIR / "silver"
GOLD_DIR = DATA_DIR / "gold"
REFERENCE_DIR = DATA_DIR / "reference"
VALIDATION_DIR = DATA_DIR / "validation"

DOCS_DIR = REPO_ROOT / "docs"
DOCS_REFERENCE_DIR = DOCS_DIR / "reference"
OUTPUTS_DIR = REPO_ROOT / "outputs"
LOGS_DIR = REPO_ROOT / "logs"

DEFAULT_WORKBOOK_NAME = "raw_data.xlsx"
TOP_LEVEL_WORKBOOK_PATH = REPO_ROOT / DEFAULT_WORKBOOK_NAME
CANONICAL_WORKBOOK_PATH = RAW_WORKBOOK_DIR / DEFAULT_WORKBOOK_NAME

CASE_PROMPT_NAME = "Candidate Case Study - SR.pdf"
TOP_LEVEL_CASE_PROMPT_PATH = REPO_ROOT / CASE_PROMPT_NAME
CANONICAL_CASE_PROMPT_PATH = DOCS_REFERENCE_DIR / CASE_PROMPT_NAME


def ensure_project_directories() -> None:
    for directory in (
        RAW_WORKBOOK_DIR,
        RAW_EXTRACTED_DIR,
        BRONZE_DIR,
        SILVER_DIR,
        GOLD_DIR,
        REFERENCE_DIR,
        VALIDATION_DIR,
        DOCS_REFERENCE_DIR,
        OUTPUTS_DIR / "figures",
        OUTPUTS_DIR / "reports",
        OUTPUTS_DIR / "tables",
        LOGS_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)


def resolve_source_workbook(workbook_path: str | None = None) -> Path:
    candidates: list[Path] = []
    if workbook_path:
        candidate = Path(workbook_path)
        if not candidate.is_absolute():
            candidate = REPO_ROOT / candidate
        candidates.append(candidate)
    candidates.extend([CANONICAL_WORKBOOK_PATH, TOP_LEVEL_WORKBOOK_PATH])

    for candidate in candidates:
        if candidate.exists():
            return candidate

    raise FileNotFoundError(
        "Unable to locate the source workbook. Expected one of "
        f"{', '.join(str(path) for path in candidates)}."
    )
