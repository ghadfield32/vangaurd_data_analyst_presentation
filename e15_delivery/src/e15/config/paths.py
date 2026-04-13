from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]

# Source workbook (shared data directory, outside e15_delivery)
SOURCE_WORKBOOK_PATH = (
    REPO_ROOT.parent / "data" / "raw" / "e15_data" / "E15 Case Study - Mobile Delivery .xlsx"
)

DATA_DIR = REPO_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
BRONZE_DIR = DATA_DIR / "bronze"
SILVER_DIR = DATA_DIR / "silver"
GOLD_DIR = DATA_DIR / "gold"
VALIDATION_DIR = DATA_DIR / "validation"

OUTPUTS_DIR = REPO_ROOT / "outputs"
FIGURES_DIR = OUTPUTS_DIR / "figures"
TABLES_DIR = OUTPUTS_DIR / "tables"
REPORTS_DIR = OUTPUTS_DIR / "reports"


def ensure_project_directories() -> None:
    for directory in (
        RAW_DIR,
        BRONZE_DIR,
        SILVER_DIR,
        GOLD_DIR,
        VALIDATION_DIR,
        FIGURES_DIR,
        TABLES_DIR,
        REPORTS_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)
