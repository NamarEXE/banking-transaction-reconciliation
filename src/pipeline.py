import logging
from pathlib import Path

from source_snapshot import read_source_snapshot, calculate_snapshot_hash
from ingestion import parse_payment_snapshot, parse_bank_snapshot
from data_quality import analyse_data_quality
from partitioning import partition_transactions
from export import export_results
from source_batch import PreparedSourceBatch
from db_loader import load_source_with_recovery

from db_connection import get_connection
from reconciliation import run_reconciliation, build_reconciliation_reports


logger = logging.getLogger(__name__)

# function to run pipeline end to end to process raw data into processed data of accepted and rejected records JSON files
def prepare_batches() -> tuple[PreparedSourceBatch, PreparedSourceBatch]:
    '''
    creates paths for bank and payments file,
    creates snapshots of the files,
    calculates hashes from snapshots,
    parses payments and bank data snapshots to get transaction data as lists[dict],
    analyses data quality and partitions data.
    prepares and returns the created batches
    '''
    bank_path = Path('data/raw/bank_transactions.csv')
    payment_path = Path('data/raw/payment_transactions.json')

    bank_snapshot = read_source_snapshot(bank_path)
    payment_snapshot = read_source_snapshot(payment_path)

    bank_hash = calculate_snapshot_hash(bank_snapshot)
    logger.info("Bank Source SHA-256: "+bank_hash)
    payment_hash = calculate_snapshot_hash(payment_snapshot)
    logger.info("Payment Source SHA-256: "+payment_hash)


    bank_transactions = parse_bank_snapshot(bank_snapshot)
    logger.info("Bank transactions ingested: %d",len(bank_transactions))

    payment_transactions = parse_payment_snapshot(payment_snapshot)
    logger.info("Payment transactions ingested: %d",len(payment_transactions))

    ## analyse data quality 
    bank_quality = analyse_data_quality(bank_transactions,"BANK")
    logger.info("Bank data quality: %d valid, %d invalid",bank_quality["valid_count"],bank_quality["invalid_count"])
    logger.info("Bank duplicate transaction IDs: %s",bank_quality["duplicate_ids"])

    payments_quality = analyse_data_quality(payment_transactions,"PAYMENT")
    logger.info("Payments data quality: %d valid, %d invalid",payments_quality["valid_count"], payments_quality["invalid_count"])
    logger.info("Payment duplicate transaction IDs: %s",payments_quality["duplicate_ids"])

    ##partionioning data
    partitioned_bank_data = partition_transactions(bank_transactions,"BANK")
    partitioned_payment_data = partition_transactions(payment_transactions,"PAYMENT")

    ## bank records partition log
    logger.info("Bank records accepted: %d",len(partitioned_bank_data["accepted_records"]))
    if(len(partitioned_bank_data["quarantined_records"])>0):
        logger.warning("Bank records quarantined: %d",len(partitioned_bank_data["quarantined_records"]))

    ## payment records partition log
    logger.info("Payment records accepted: %d",len(partitioned_payment_data["accepted_records"]))
    if(len(partitioned_payment_data["quarantined_records"])>0):
        logger.warning("Payments records quarantined: %d",len(partitioned_payment_data["quarantined_records"]))

    # Prepare Batch
    bank_batch = PreparedSourceBatch(
        source_system = partitioned_bank_data['source'],
        filename = bank_path.name,
        source_sha256 = bank_hash,
        total_records=len(bank_transactions),
        accepted_records=partitioned_bank_data['accepted_records'],
        quarantined_records=partitioned_bank_data['quarantined_records'])

    logger.info(f'BANK BATCH PREPARED: {bank_batch.total_records} total, {len(bank_batch.accepted_records)} accepted, {len(bank_batch.quarantined_records)} quarantined')

    payment_batch = PreparedSourceBatch(
        source_system = partitioned_payment_data['source'],
        filename = payment_path.name,
        source_sha256 = payment_hash,
        total_records=len(payment_transactions),
        accepted_records=partitioned_payment_data['accepted_records'],
        quarantined_records=partitioned_payment_data['quarantined_records']
    )
    logger.info(f'PAYMENT BATCH PREPARED: {payment_batch.total_records} total, {len(payment_batch.accepted_records)} accepted, {len(payment_batch.quarantined_records)} quarantined')


    ##export partitions:
    ##checks output directory exists and if not creates it
    Path("data/processed").mkdir(
    parents=True,
    exist_ok=True
    )

    export_results(partitioned_bank_data,"data/processed/bank_accepted.json","data/processed/bank_quarantine.json")
    export_results(partitioned_payment_data,"data/processed/payment_accepted.json","data/processed/payment_quarantine.json")

    logger.info("results exported successfully")
    return bank_batch, payment_batch


def run_pipeline() -> dict:
    '''
    calls prepare_batches function for both payment and bank batch and passes that to db_loader.load_source_with_recovery to load the batch data to DB.
    then runs reconciliation on the 2 batches loaded and generates 3 reports for the reconciliations
    returns a dictionary of bank_batch_id, payment_batch_id and reports:{}
    '''
    ##start pipeline
    logger.info("Banking reconciliation ingestion pipeline started")

    # prepare batches
    bank_batch, payment_batch = prepare_batches()

    # load batches
    bank_batch_id = load_source_with_recovery(bank_batch)
    logger.info(f'Bank Transactions Batch Processed, batch_id = {bank_batch_id}')
    payment_batch_id = load_source_with_recovery(payment_batch)
    logger.info(f'Payment Transactions Batch Processed, batch_id = {payment_batch_id}')
    logger.info(f'Batches: {bank_batch_id}, {payment_batch_id} processed.')


    # start reconciliation and build reports:
    logger.info(f"Starting Reconciliation for bank batch: {bank_batch_id}, and payment batch {payment_batch_id}")
    with get_connection() as connection:
        reconciliation_result = run_reconciliation(connection, bank_batch_id, payment_batch_id)

    reports = build_reconciliation_reports(reconciliation_result)

    logger.info("reconciliation completed successfully and reports generated.")

    # logging of reports
    # declare logging variables
    total_transactions = len(reports["detailed_report"])

    if total_transactions != 0:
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
            matched_percentage_of_total = matched_summary['percentage_of_total']
            logger.info(f"MATCHED transactions: {matched_count}")
            logger.info(f"MATCHED rate: {matched_percentage_of_total}%")

        exception_count = len(reports['exception_report'])
        if exception_count > 0:
            logger.warning(f"Reconciliation Exception Identified: {exception_count}")
        # log report findings
        logger.info(f"Total transactions reconciled: {total_transactions}")

    else:
        logger.warning("0 transactions in reconciliation")
        logger.info("MATCHED rate: N/A")


    # finish pipeline run:
    logger.info('Pipeline Run Complete, batches prepared and processed and reconciliation completed')
    return {'bank_batch_id':bank_batch_id, 'payment_batch_id':payment_batch_id, 'reports':reports}



# main pipeline run
if __name__ == "__main__":

    ##configure logger
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    try:
        run_pipeline()
    except Exception:
        logger.exception("Banking pipeline failed")
        raise


