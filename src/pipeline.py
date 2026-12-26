import logging
from pathlib import Path

from file_utils import read_source_snapshot, calculate_snapshot_hash
from ingest import parse_payment_snapshot, parse_bank_snapshot
from data_quality import analyse_data_quality
from quarantine import partition_transactions, export_results
from source_batch import PreparedSourceBatch
from db_loader import load_source_with_recovery


##configure logger
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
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


def run_pipeline() -> tuple[int, int]:
    '''
    calls prepare_batches function for both payment and bank batch and passes that to db_loader.load_source_with_recovery to load the batch data to DB.
    '''
    ##start pipeline
    logger.info("Banking reconciliation ingestion pipeline started")
    bank_batch, payment_batch = prepare_batches()

    bank_batch_id = load_source_with_recovery(bank_batch)
    logger.info(f'Bank Transactions Batch Processed, batch_id = {bank_batch_id}')

    payment_batch_id = load_source_with_recovery(payment_batch)
    logger.info(f'Payment Transactions Batch Processed, batch_id = {payment_batch_id}')

    logger.info(f'Pipeline Run Completed. Batches: {bank_batch_id}, {payment_batch_id} processed.')
    return bank_batch_id, payment_batch_id



# main pipeline run
if __name__ == "__main__":
    
    try:
        run_pipeline()
    except Exception:
        logger.exception("Banking pipeline failed")
        raise


