import logging

from source_snapshot import read_source_snapshot, calculate_snapshot_hash
from ingestion import parse_payment_snapshot, parse_bank_snapshot
from data_quality import analyse_data_quality
from partitioning import partition_transactions
from export import export_results
from source_batch import PreparedSourceBatch
from db_loader import load_source_with_recovery
from paths import (
    BANK_SOURCE_PATH,
    PAYMENT_SOURCE_PATH,
    PAYMENT_ACCEPTED_PATH,
    PAYMENT_QUARANTINE_PATH,
    BANK_ACCEPTED_PATH,
    BANK_QUARANTINE_PATH,
    PROCESSED_DATA_DIR
)
from db_connection import get_connection
from reconciliation import run_reconciliation, build_reconciliation_reports


logger = logging.getLogger(__name__)


def prepare_batches() -> tuple[PreparedSourceBatch, PreparedSourceBatch]:
    """Prepare BANK and PAYMENT source batches for database loading.

    Capture immutable source snapshots, calculate SHA-256 digests and
    parse the CSV and JSON transaction records.

    Analyse data quality and partition transactions into accepted and
    quarantined records. Construct and validate both source batches
    before exporting the processed records to JSON files.

    Create the processed data directory if it does not exist.
    Database loading is performed separately.

    Returns:
        A tuple containing the prepared BANK batch followed by
        the prepared PAYMENT batch.

    Raises:
        FileNotFoundError: If a required source file is missing.
        ValueError: If source parsing or batch validation fails due
            to invalid values.
        TypeError: If batch attributes have invalid data types.
        RuntimeError: If partitioned record counts do not reconcile.
        OSError: If a filesystem operation fails.
    """
    bank_snapshot = read_source_snapshot(BANK_SOURCE_PATH)
    payment_snapshot = read_source_snapshot(PAYMENT_SOURCE_PATH)

    bank_hash = calculate_snapshot_hash(bank_snapshot)
    payment_hash = calculate_snapshot_hash(payment_snapshot)

    logger.info("Bank Source SHA-256: " + bank_hash)
    logger.info("Payment Source SHA-256: " + payment_hash)

    bank_transactions = parse_bank_snapshot(bank_snapshot)
    payment_transactions = parse_payment_snapshot(payment_snapshot)

    logger.info("Bank transactions ingested: %d", len(bank_transactions))
    logger.info("Payment transactions ingested: %d", len(payment_transactions))

    # analyse data quality
    bank_quality = analyse_data_quality(bank_transactions, "BANK")
    logger.info(
        "Bank data quality: %d valid, %d invalid",
        bank_quality["valid_count"],
        bank_quality["invalid_count"]
    )
    logger.info("Bank duplicate transaction IDs: %s", bank_quality["duplicate_ids"])

    payment_quality = analyse_data_quality(payment_transactions, "PAYMENT")
    logger.info(
        "Payments data quality: %d valid, %d invalid",
        payment_quality["valid_count"],
        payment_quality["invalid_count"]
    )
    logger.info(
        "Payment duplicate transaction IDs: %s",
        payment_quality["duplicate_ids"]
    )

    partitioned_bank_data = partition_transactions(bank_transactions, "BANK")
    partitioned_payment_data = partition_transactions(payment_transactions, "PAYMENT")

    # log partition results
    logger.info(
        "Bank records accepted: %d",
        len(partitioned_bank_data["accepted_records"])
    )
    if (len(partitioned_bank_data["quarantined_records"]) > 0):
        logger.warning(
            "Bank records quarantined: %d",
            len(partitioned_bank_data["quarantined_records"])
        )

    logger.info(
        "Payment records accepted: %d",
        len(partitioned_payment_data["accepted_records"])
    )
    if (len(partitioned_payment_data["quarantined_records"]) > 0):
        logger.warning(
            "Payments records quarantined: %d",
            len(partitioned_payment_data["quarantined_records"])
        )

    # Prepare Batches:
    bank_batch = PreparedSourceBatch(
        source_system=partitioned_bank_data['source'],
        filename=BANK_SOURCE_PATH.name,
        source_sha256=bank_hash,
        total_records=len(bank_transactions),
        accepted_records=partitioned_bank_data['accepted_records'],
        quarantined_records=partitioned_bank_data['quarantined_records']
    )

    logger.info(
        f"BANK BATCH PREPARED: {bank_batch.total_records} total records, "
        f"{len(bank_batch.accepted_records)} accepted records, "
        f"{len(bank_batch.quarantined_records)} quarantined records"
    )

    payment_batch = PreparedSourceBatch(
        source_system=partitioned_payment_data['source'],
        filename=PAYMENT_SOURCE_PATH.name,
        source_sha256=payment_hash,
        total_records=len(payment_transactions),
        accepted_records=partitioned_payment_data['accepted_records'],
        quarantined_records=partitioned_payment_data['quarantined_records']
    )
    logger.info(
        f"PAYMENT BATCH PREPARED: {payment_batch.total_records} total records, "
        f"{len(payment_batch.accepted_records)} accepted records, "
        f"{len(payment_batch.quarantined_records)} quarantined records."
    )

    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    export_results(partitioned_bank_data, BANK_ACCEPTED_PATH, BANK_QUARANTINE_PATH)
    export_results(partitioned_payment_data, PAYMENT_ACCEPTED_PATH, PAYMENT_QUARANTINE_PATH)
    logger.info("results exported successfully")

    return bank_batch, payment_batch


def run_pipeline() -> dict:
    """Execute the banking transaction reconciliation pipeline.

    Prepare BANK and PAYMENT batches, load each source independently
    with duplicate conflict recovery and reconcile the returned batch IDs.

    Previously completed batches are reused when the source system and
    file hash match. Each source load uses a separate database transaction,
    allowing a subsequent execution to reuse a successfully completed
    batch following a partial pipeline failure.

    Build reconciliation reports and log processing statistics.
    Unrecovered exceptions propagate to the caller.

    Returns:
        A dictionary containing:
            bank_batch_id: Database identifier of the BANK batch.
            payment_batch_id: Database identifier of the PAYMENT batch.
            reports: Detailed, summary and exception reports.
    """
    logger.info("Banking reconciliation ingestion pipeline started")

    bank_batch, payment_batch = prepare_batches()

    bank_batch_id = load_source_with_recovery(bank_batch)
    logger.info(f'Bank Transactions Batch Processed, batch_id = {bank_batch_id}')

    payment_batch_id = load_source_with_recovery(payment_batch)
    logger.info(f'Payment Transactions Batch Processed, batch_id = {payment_batch_id}')

    logger.info(f'Batches: {bank_batch_id}, {payment_batch_id} processed.')

    # Reconcile the batch IDs returned by this run, including
    # previously completed batches reused during replay.
    logger.info(
        f"Starting Reconciliation for bank batch_id: {bank_batch_id}, "
        f"and payment batch_id: {payment_batch_id}"
    )

    with get_connection() as connection:
        reconciliation_results = run_reconciliation(connection, bank_batch_id, payment_batch_id)

    reports = build_reconciliation_reports(reconciliation_results)

    logger.info("reconciliation completed successfully and reports generated.")

    # logging of reports
    total_transactions = len(reports["detailed_report"])

    if total_transactions != 0:
        # matched logging:
        matched_summary = next(
            (
                status_summary
                for status_summary in reports['summary_report']
                if status_summary['reconciliation_status'] == 'MATCHED'
            ),
            None
        )
        if matched_summary is None:
            logger.info("No MATCHED transactions")
            logger.info("MATCHED rate: 0.00%")
        else:
            matched_count = matched_summary['status_count']
            matched_percentage = matched_summary['percentage_of_total']
            logger.info(f"MATCHED transactions: {matched_count}")
            logger.info(f"MATCHED rate: {matched_percentage}%")

        # exception logging
        exception_count = len(reports['exception_report'])
        if exception_count > 0:
            logger.warning(f"Reconciliation Exception Identified: {exception_count}")

        # log total reconciled
        logger.info(f"Total transactions reconciled: {total_transactions}")
    else:
        logger.warning("0 transactions in reconciliation")
        logger.info("MATCHED rate: N/A")

    # finish pipeline run:
    logger.info(
        "Pipeline Run Complete, batches prepared and "
        "processed and reconciliation completed"
    )
    return {
        'bank_batch_id': bank_batch_id,
        'payment_batch_id': payment_batch_id,
        'reports': reports
    }


# main pipeline run
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    try:
        run_pipeline()
    except Exception:
        logger.exception("Banking pipeline failed")
        raise
