from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
DATABASE_DIR = PROJECT_ROOT / "database"

BANK_SOURCE_PATH = RAW_DATA_DIR / "bank_transactions.csv"
PAYMENT_SOURCE_PATH = RAW_DATA_DIR / "payment_transactions.json"

BANK_ACCEPTED_PATH = PROCESSED_DATA_DIR / "bank_accepted.json"
BANK_QUARANTINE_PATH = PROCESSED_DATA_DIR / "bank_quarantine.json"

PAYMENT_ACCEPTED_PATH = PROCESSED_DATA_DIR / "payment_accepted.json"
PAYMENT_QUARANTINE_PATH = PROCESSED_DATA_DIR / "payment_quarantine.json"

RECONCILIATION_SQL_PATH = DATABASE_DIR / "reconciliation.sql"