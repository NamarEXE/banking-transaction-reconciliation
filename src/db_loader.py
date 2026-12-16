from psycopg.types.json import Jsonb
from psycopg.errors import UniqueViolation
from db_connection import get_connection
from decimal import Decimal
from datetime import date
import json
from file_utils import calculate_file_hash

# Create a new ingestion batch and return the batch_id
def create_ingestion_batch(connection,source_system,filename, total_records, source_sha256):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO ingestion_batches (
                source_system,
                source_filename,
                status,
                total_records,
                source_sha256
            )
            VALUES (%s, %s, %s, %s, %s)
            RETURNING batch_id;
            """,
            (
                source_system,
                filename,
                "STARTED",
                total_records,
                source_sha256
            )
        )
        result = cursor.fetchone()
        return result[0]

def find_existing_batch(connection, source_system, source_sha256):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT batch_id
            FROM ingestion_batches
            WHERE source_system = %s AND source_sha256 = %s and status = 'COMPLETED';
            """,
            (source_system, source_sha256)
        )
        result = cursor.fetchone()
        if result:
            return result[0]
        else:
            return None


# Insert accepted transactions into the transactions table return the number of inserted rows
def insert_accepted_transactions(connection, batch_id, transactions):
    inserted_counter = 0

    with connection.cursor() as cursor:
        for transaction in transactions:
            cursor.execute(
                """
                INSERT INTO transactions (
                    batch_id,
                    transaction_id,
                    account_id,
                    transaction_date,
                    amount,
                    currency,
                    transaction_type,
                    status
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
                """,
                (
                    batch_id,
                    transaction["transaction_id"],
                    transaction["account_id"],
                    date.fromisoformat(transaction["transaction_date"]),
                    Decimal(transaction["amount"]),
                    transaction["currency"],
                    transaction["transaction_type"],
                    transaction["status"]
                )
            )
            inserted_counter += cursor.rowcount

    return inserted_counter  # Return the number of inserted rows

# Insert quarantined records into the quarantine_records table and return the number of inserted rows
def insert_quarantined_records(connection, batch_id, transactions):
    inserted_counter = 0
    with connection.cursor() as cursor: 
    
        for transaction in transactions:
            raw_record = transaction["record"]

            if isinstance(raw_record, dict):
                transaction_id = raw_record.get("transaction_id")
            else:
                transaction_id = None

            if (not isinstance(transaction_id, str) or not transaction_id.strip() or len(transaction_id) > 50):
                transaction_id = None

            cursor.execute(
                """
                INSERT INTO quarantine_records ( 
                    transaction_id,
                    raw_record,
                    rejection_reasons,
                    batch_id
                )
                VALUES (%s, %s, %s, %s);
                """,
                (
                    transaction_id,
                    Jsonb(transaction["record"]),
                    transaction["reasons"],
                    batch_id
                )
            )
            inserted_counter += cursor.rowcount
    return inserted_counter  # Return the number of inserted rows

# complete the ingestion batch by updating its status, counts and completed_at timestamp; 
# check batch exists and counts reconcile;
def complete_ingestion_batch(connection, batch_id, accepted_count, quarantined_count):
    with connection.cursor() as cursor:

        # Check if the batch_id exists in the ingestion_batches table
        cursor.execute("select status,total_records from ingestion_batches where batch_id = %s",(batch_id,))
        result = cursor.fetchone()
        if result is None:
            raise ValueError("Batch ID "+str(batch_id)+" does not exist in ingestion_batches table")
        
        status,total_records = result

        # Check if the counts reconcile
        if accepted_count + quarantined_count != total_records:
            raise ValueError("Batch Records counts do not reconcile")

        # check batch is in STARTED status before completing it
        if status != "STARTED":
            raise ValueError("Batch ID: "+str(batch_id)+" cannot be completed from current status: "+status)

        # update the ingestion_batches table with the completed status, counts and completed_at timestamp
        cursor.execute(
            """
            UPDATE ingestion_batches
            SET status = %s,
            completed_at = NOW(), 
            accepted_count = %s, 
            quarantined_count = %s
            WHERE batch_id = %s;
            """,
            ("COMPLETED", accepted_count, quarantined_count, batch_id)
        )

        # verify update affected exactly one row
        if cursor.rowcount != 1:
            raise RuntimeError(
                f"Expected to update one batch, updated {cursor.rowcount}"
            )


# loads source file data to database
# checks prior to loading
def load_source_to_database(connection, source_system, filename,file_path, accepted_records, quarantined_records, total_records):
    if total_records != len(accepted_records) + len(quarantined_records):
        raise ValueError("Total records count does not match the sum of accepted and quarantined records for source system: "+source_system+" and file: "+filename)


    # create hash of file to load:
    source_sha256 = calculate_file_hash(file_path)

    # get existing batch id if the file hash and source system is already in ingestion_batches table with status COMPLETED
    existing_batch_id = find_existing_batch(connection, source_system, source_sha256)

    # if already loaded return existing batch id
    if existing_batch_id is not None:
        print(f"FILE ALREADY PROCESSED."
              f"Existing batch ID: {existing_batch_id}"
              )
        return existing_batch_id

    # create a new ingestion batch
    batch_id = create_ingestion_batch(connection, source_system, filename, total_records, source_sha256)
    print("Created ingestion batch:", batch_id)

    # insert accepted transactions
    inserted_count = insert_accepted_transactions(connection, batch_id, accepted_records)
    print(inserted_count, " accepted transactions inserted into the database")
    
    # insert quarantined transactions
    quarantined_count = insert_quarantined_records(connection, batch_id, quarantined_records)
    print(quarantined_count, " quarantined transactions inserted into the database")
    
    # update batch completion
    complete_ingestion_batch(connection, batch_id, inserted_count, quarantined_count)



    # Verify the counts in the database
    with connection.cursor() as cursor:
        cursor.execute(
        "SELECT COUNT(*) FROM transactions WHERE batch_id = %s", (batch_id,))
        print("DB accepted count:", cursor.fetchone()[0])

        cursor.execute(
        "SELECT COUNT(*) FROM quarantine_records WHERE batch_id = %s", (batch_id,))
        print("DB quarantined count:", cursor.fetchone()[0])

        cursor.execute(
            """
            SELECT status, total_records, accepted_count,
                quarantined_count, completed_at
            FROM ingestion_batches
            WHERE batch_id = %s;
            """,
            (batch_id,)
        )

        print("Batch details:", cursor.fetchone())
    return batch_id


# load with checks if file already processed
def load_source_with_recovery(
    source_system,
    filename,
    file_path,
    accepted_records,
    quarantined_records,
    total_records
):
    try:
        with get_connection() as connection:
            return load_source_to_database(
                connection,
                source_system,
                filename,
                file_path,
                accepted_records,
                quarantined_records,
                total_records
            )
    except UniqueViolation as error:
        # Recover only if the source hash unique index
        # caused the exception.
        if error.diag.constraint_name != "sourcefilehash":
            raise


    # checks if batch already exists it returns existing batch for idempotency
    # else if we had a unique-constraint conflict but no existing batch was found then that will be raised as a error
    file_hash = calculate_file_hash(file_path)
    with get_connection() as connection:
        result =find_existing_batch(connection, source_system, file_hash)
        if result is not None:
            return result
        else:
            raise RuntimeError(
                "UniqueViolation occurred but no existing batch found for source system: "
                + source_system
                + " and file hash: "
                + file_hash
            )
    


if __name__ == "__main__":

    with open(
        "data/processed/bank_accepted.json",
        encoding="utf-8"
    ) as file:
        bank_accepted = json.load(file)

    with open(
        "data/processed/bank_quarantine.json",
        encoding="utf-8"
    ) as file:
        bank_quarantined = json.load(file)

    batch_id = load_source_with_recovery(
        "BANK",
        "bank_transactions.csv",
        "data/raw/bank_transactions.csv",
        bank_accepted,
        bank_quarantined,
        100
    )

    print("Recovered batch ID:", batch_id)

    assert batch_id == 119, (
        f"Expected existing batch 119, got {batch_id}"
    )

    print("PASS: Recovery wrapper returned the existing batch")