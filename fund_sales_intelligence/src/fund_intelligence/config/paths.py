from pathlib import Path

PIPELINE_ROOT = Path(__file__).resolve().parents[3]

DATA_DIR = PIPELINE_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
RAW_TRANSACTIONS_DIR = RAW_DIR / "transactions"
RAW_DECODER_DIR = RAW_DIR / "decoder"
RAW_REFERENCE_DIR = RAW_DIR / "reference"
RAW_EXTRACTED_DIR = RAW_DIR / "extracted"
BRONZE_DIR = DATA_DIR / "bronze"
SILVER_DIR = DATA_DIR / "silver"
GOLD_DIR = DATA_DIR / "gold"
VALIDATION_DIR = DATA_DIR / "validation"

DOCS_DIR = PIPELINE_ROOT / "docs"
DOCS_REFERENCE_DIR = DOCS_DIR / "reference"
OUTPUTS_DIR = PIPELINE_ROOT / "outputs"

DECODER_FILE_NAME = "Decoder-file.xlsx"
DECODER_PATH = RAW_DECODER_DIR / DECODER_FILE_NAME

TRANSACTION_FILE_NAMES = ["file1.txt", "file2.txt", "file3.txt", "file4.txt"]


def ensure_project_directories() -> None:
    for directory in (
        RAW_TRANSACTIONS_DIR,
        RAW_DECODER_DIR,
        RAW_REFERENCE_DIR,
        RAW_EXTRACTED_DIR,
        BRONZE_DIR,
        SILVER_DIR,
        GOLD_DIR,
        VALIDATION_DIR,
        DOCS_REFERENCE_DIR,
        OUTPUTS_DIR / "figures",
        OUTPUTS_DIR / "reports",
        OUTPUTS_DIR / "tables" / "tableau",
        OUTPUTS_DIR / "tables" / "power_bi",
    ):
        directory.mkdir(parents=True, exist_ok=True)


def require_decoder() -> Path:
    if not DECODER_PATH.exists():
        raise FileNotFoundError(
            f"Decoder file not found at {DECODER_PATH}. "
            "Place Decoder-file.xlsx in data/raw/decoder/ before running this pipeline."
        )
    return DECODER_PATH


def require_transaction_files() -> list[Path]:
    missing = [
        RAW_TRANSACTIONS_DIR / name
        for name in TRANSACTION_FILE_NAMES
        if not (RAW_TRANSACTIONS_DIR / name).exists()
    ]
    if missing:
        raise FileNotFoundError(
            f"Missing transaction files: {', '.join(str(p) for p in missing)}"
        )
    return [RAW_TRANSACTIONS_DIR / name for name in TRANSACTION_FILE_NAMES]
