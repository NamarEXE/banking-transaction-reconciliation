import json
from unittest.mock import patch

import db_loader


with open("data/processed/bank_accepted.json", encoding="utf-8") as f:
    bank_accepted = json.load(f)

with open("data/processed/bank_quarantine.json", encoding="utf-8") as f:
    bank_quarantined = json.load(f)

file_path = "data/raw/bank_transactions.csv"
file_hash = db_loader.calculate_file_hash(file_path)

# Confirm the committed batch exists
with db_loader.get_connection() as connection:
    existing_id = db_loader.find_existing_batch(
        connection, "BANK", file_hash
    )

assert existing_id is not None

# Save the real function before mocking it
real_lookup = db_loader.find_existing_batch
lookup_count = 0


def simulated_lookup(connection, source_system, source_sha256):
    global lookup_count
    lookup_count += 1

    # Simulate two processes initially seeing no completed batch
    if lookup_count == 1:
        return None

    # During recovery, use the real database lookup
    return real_lookup(connection, source_system, source_sha256)


with patch.object(
    db_loader,
    "find_existing_batch",
    side_effect=simulated_lookup
):
    recovered_id = db_loader.load_source_with_recovery(
        "BANK",
        "bank_transactions.csv",
        file_path,
        bank_accepted,
        bank_quarantined,
        100
    )

assert recovered_id == existing_id
assert lookup_count == 2

print("PASS: UniqueViolation recovery returned batch:", recovered_id)

# Verify database state
with db_loader.get_connection() as connection:
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT COUNT(*)
            FROM ingestion_batches
            WHERE source_system = %s
              AND source_sha256 = %s
              AND status = 'COMPLETED';
            """,
            ("BANK", file_hash)
        )

        count = cursor.fetchone()[0]
        assert count == 1

print("PASS: No duplicate completed batch persisted")