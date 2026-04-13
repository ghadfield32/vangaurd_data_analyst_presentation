"""
Data contracts for the fund_sales_intelligence pipeline.

Decoder file structure (confirmed from Decoder-file.xlsx):
- Single sheet: "Sheet1"
- 6 columns: Broker Name, Broker Decoder, City Name, City Decoder,
  Morningstar Category, MS Category Decoder
- 6,822 rows — each row is a (broker, city, category) combination.
  IDs repeat across rows; extract_raw.py deduplicates per decoder type.
"""

from dataclasses import dataclass

# Transaction file schema
# Source: file1.txt through file4.txt (semicolon-delimited)
TRANSACTION_SEPARATOR = ";"

TRANSACTION_REQUIRED_COLUMNS = [
    "broker_decoder",
    "territory",
    "city_decoder",
    "ms_cat_decoder",
    "zip",
    "client",
    "opportunity",
]

TRANSACTION_NUMERIC_COLUMNS = ["client", "opportunity"]
TRANSACTION_STRING_COLUMNS = [
    "broker_decoder",
    "territory",
    "city_decoder",
    "ms_cat_decoder",
    "zip",
]

# Territory encoding: prefix I = IBD, prefix W = Wirehouse, followed by numeric territory number
TERRITORY_PATTERN = r"^[IW]\d+$"
TERRITORY_IBD_PREFIX = "I"
TERRITORY_WIREHOUSE_PREFIX = "W"


@dataclass(frozen=True)
class DecoderSheetContract:
    """Expected structure of one decoder sheet.

    Update sheet_name and id_column / name_column to match
    the actual Decoder-file.xlsx after inspection.
    """

    sheet_name: str
    id_column: str
    name_column: str


DECODER_CONTRACT: dict[str, DecoderSheetContract] = {
    "broker": DecoderSheetContract(
        sheet_name="Sheet1",
        id_column="Broker Decoder",
        name_column="Broker Name",
    ),
    "city": DecoderSheetContract(
        sheet_name="Sheet1",
        id_column="City Decoder",
        name_column="City Name",
    ),
    "category": DecoderSheetContract(
        sheet_name="Sheet1",
        id_column="MS Category Decoder",
        name_column="Morningstar Category",
    ),
}

# Derived silver column names (not configurable — these are the pipeline's output spec)
SILVER_CHANNEL_COLUMN = "channel"
SILVER_TERRITORY_NUM_COLUMN = "territory_num"
SILVER_MARKET_SHARE_COLUMN = "market_share_pct"
SILVER_OPPORTUNITY_GAP_COLUMN = "opportunity_gap"
SILVER_HAS_CLIENT_COLUMN = "has_client_sales"
SILVER_HAS_OPPORTUNITY_COLUMN = "has_opportunity"
