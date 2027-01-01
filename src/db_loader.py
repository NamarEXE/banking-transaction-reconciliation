from psycopg.types.json import Jsonb
from psycopg.errors import UniqueViolation
from decimal import Decimal
from datetime import date
import logging

from db_connection import get_connection
from psycopg import Connection
from source_batch import PreparedSourceBatch

logger = logging.getLogger(__name__)


def create_ingestion_batch(connection: Connection, source_system: str, filename: str, total_records: int, source_sha256: str) -> int:
    """Creates a new ingestion batch with status = "STARTED" in the ingestion_batches table and returns the batch_id.

    Args:
        connection: A psycopg Connection object to the database.
        source_system: The source system name of the transactions.
        filename: The name of the source file being processed.
        total_records: The total number of records in the source file.
        source_sha256: The SHA256 hash of the source file.

    Returns:
        The batch_id of the newly created ingestion batch.
    """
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


def find_existing_batch(connection: Connection, source_system: str, source_sha256: str) -> int | None:
    """Find a completed ingestion batch using its source system and SHA-256 hash.

    Args:
        connection: A psycopg Connection object to the database.
        source_system: The source system name of the transactions.
        source_sha256: The SHA256 hash of the source file.

    Returns:
        The batch_id of the existing ingestion batch, or None if not found.
    """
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


def insert_accepted_transactions(connection: Connection, batch_id: int, transactions: list[dict]) -> int:
    """Insert accepted transactions into the transactions table.

    Associate each transaction with its ingestion batch. Convert
    transaction dates to date objects and financial amounts to Decimal
    objects before insertion.

    Args:
        connection: Active PostgreSQL database connection.
        batch_id: Identifier of the associated ingestion batch.
        transactions: List of accepted transaction dictionaries.

    Returns:
        The number of inserted records, or zero for an empty list.
    """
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


def insert_quarantined_records(connection: Connection, batch_id: int, transactions: list[dict]) -> int:
    """Insert rejected transactions into the quarantine_records table.

    Preserve each original record as JSONB alongside its rejection
    reasons and associated ingestion batch ID. Store a null transaction
    ID when the original identifier is missing or invalid.

    Args:
        connection: Active PostgreSQL database connection.
        batch_id: Identifier of the associated ingestion batch.
        transactions: List of quarantined records and rejection reasons.

    Returns:
        The number of inserted records, or zero for an empty list.
    """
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


def complete_ingestion_batch(connection: Connection, batch_id: int, accepted_count: int, quarantined_count: int) -> None:
    """Mark an ingestion batch as completed.

    Verify that the batch exists, has STARTED status and that the
    accepted and quarantined counts reconcile with the source total.

    Update the batch status, record counts and completion timestamp
    in a single SQL statement.

    Args:
        connection: Active PostgreSQL database connection.
        batch_id: Identifier of the ingestion batch.
        accepted_count: Number of accepted transactions.
        quarantined_count: Number of quarantined transactions.

    Raises:
        ValueError: If the batch does not exist, is not in STARTED
            status or the record counts do not reconcile.
        RuntimeError: If the update does not affect exactly one row.
    """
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
            completed_at = clock_timestamp(),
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


def load_source_to_database(connection: Connection, batch: PreparedSourceBatch) -> int:
    """Load a prepared source batch into PostgreSQL.

    Validate record counts and check for an existing completed batch
    using the source system and SHA-256 hash to ensure file-level
    idempotency.

    If no completed batch exists, create a new ingestion batch,
    insert accepted and quarantined records and mark the batch
    as completed.

    The caller is responsible for managing the database transaction,
    including committing or rolling back changes.

    Args:
        connection: Active PostgreSQL database connection.
        batch: Prepared source batch containing source metadata,
            accepted transactions and quarantined records.

    Returns:
        The existing completed batch ID or the newly created batch ID.

    Raises:
        ValueError: If record counts do not reconcile or batch
            completion validation fails.
        RuntimeError: If batch completion does not update exactly
            one row.
    """
    if batch.total_records != len(batch.accepted_records) + len(batch.quarantined_records):
        raise ValueError("Total records count does not match the sum of accepted and quarantined records for source system: "+batch.source_system+" and file: "+batch.filename)

    # get existing batch id if the file hash and source system is already in ingestion_batches table with status COMPLETED
    existing_batch_id = find_existing_batch(connection, batch.source_system, batch.source_sha256)

    # if already loaded return existing batch id
    if existing_batch_id is not None:
        logger.info(f"FILE ALREADY PROCESSED. Batch already exists for source system {batch.source_system}, Existing batch ID: {existing_batch_id}. Existing batch will be re-used.")
        return existing_batch_id

    # create a new ingestion batch
    batch_id = create_ingestion_batch(connection, batch.source_system, batch.filename, batch.total_records, batch.source_sha256)
    logger.info(f"Created ingestion batch: {batch_id}")

    # insert accepted transactions
    inserted_count = insert_accepted_transactions(connection, batch_id, batch.accepted_records)
    logger.info(f"{inserted_count} accepted transactions inserted into the database")

    # insert quarantined transactions
    quarantined_count = insert_quarantined_records(connection, batch_id, batch.quarantined_records)
    logger.info(f"{quarantined_count} quarantined transactions inserted into the database")

    # update batch completion
    complete_ingestion_batch(connection, batch_id, inserted_count, quarantined_count)

    # Verify the counts in the database
    with connection.cursor() as cursor:
        cursor.execute(
        "SELECT COUNT(*) FROM transactions WHERE batch_id = %s", (batch_id,))
        logger.debug(f"DB accepted count: {cursor.fetchone()[0]}")

        cursor.execute(
        "SELECT COUNT(*) FROM quarantine_records WHERE batch_id = %s", (batch_id,))
        logger.debug(f"DB quarantined count: {cursor.fetchone()[0]}")

        cursor.execute(
            """
            SELECT status, total_records, accepted_count,
                quarantined_count, completed_at
            FROM ingestion_batches
            WHERE batch_id = %s;
            """,
            (batch_id,)
        )

        logger.debug(f"Batch details: {cursor.fetchone()}")
    return batch_id


def load_source_with_recovery(batch:PreparedSourceBatch) -> int:
    """Load a prepared source batch with duplicate conflict recovery.

    Manage the database connection and transaction lifecycle.
    If concurrent processing causes a sourcefilehash unique index
    violation, open a new connection and retrieve the existing
    completed batch.

    Args:
        batch: Prepared source batch containing validated metadata,
            accepted transactions and quarantined records.

    Returns:
        The newly created or existing completed batch ID.

    Raises:
        UniqueViolation: If an unrelated unique constraint is violated.
        RuntimeError: If a recognised duplicate conflict occurs but
            no existing completed batch can be found.
    """
    try:
        with get_connection() as connection:
            return load_source_to_database(connection, batch)
    except UniqueViolation as error:
        # Recover only if the source hash unique index
        # caused the exception.
        if error.diag.constraint_name != "sourcefilehash":
            raise
        logger.warning(f"duplicate batch conflict occurred for source: {batch.source_system}, filename: {batch.filename}. Recovery will be attempted.")


    # checks if batch already exists it returns existing batch for idempotency
    # else if we had a unique-constraint conflict but no existing batch was found then that will be raised as a error
    file_hash = batch.source_sha256
    with get_connection() as connection:
        result = find_existing_batch(connection, batch.source_system, file_hash)
        if result is not None:
            logger.info(f"batch details for existing batch. source_system: {batch.source_system}, recovered batch_id: {result}")
            return result
        else:
            raise RuntimeError(f"UniqueViolation occurred but no existing batch found for source system: {batch.source_system}, file_name: {batch.filename} and file hash: {file_hash}")
