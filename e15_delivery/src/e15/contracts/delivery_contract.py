import datetime

# Raw column names exactly as they appear in the workbook
RAW_COLUMNS = (
    "Order ID",
    "Order Submitted",
    "Order Delivered",
    "Vendor",
    "Item Count",
    "Section",
)

SHEET_NAME = "Delivery"
WORKBOOK_NAME = "E15 Case Study - Mobile Delivery .xlsx"

# Event configuration
EVENT_START_TIME = datetime.time(13, 20, 0)  # 1:20 PM
EVENT_START_MINUTES_FROM_MIDNIGHT = 13 * 60 + 20  # 800

# Vendors in the dataset
VENDORS = ("Abe", "Bob", "Cathy", "Dave", "Eli", "Frank")

# Game phase bin boundaries (minutes from event start)
GAME_PHASE_BINS = [-999, 0, 30, 60, 90, 999]
GAME_PHASE_LABELS = ["Pre-Event", "0-30 min", "30-60 min", "60-90 min", "90+ min"]

# Item count bucket boundaries
ITEM_BUCKET_BINS = [0, 2, 4, 99]
ITEM_BUCKET_LABELS = ["1-2 items", "3-4 items", "5+ items"]

# Service-level thresholds (minutes)
SLA_10 = 10
SLA_15 = 15
SLA_20 = 20

# Minimum section order volume for section-level analysis (avoids small-n artifacts)
MIN_SECTION_ORDERS = 5

# Long-delay flag percentile
LONG_DELAY_PERCENTILE = 0.90
