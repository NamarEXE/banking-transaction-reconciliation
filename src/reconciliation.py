from psycopg.rows import dict_row
from paths import RECONCILIATION_SQL_PATH
from psycopg import Connection


def validate_batch_pair(connection: Connection, bank_batch_id: int, payment_batch_id: int) -> None:
    """Validate a pair of completed BANK and PAYMENT ingestion batches.

    Both batch IDs must be distinct positive integers and reference
    existing batches belonging to their expected source systems.
    Both batches must have COMPLETED status and populated completion
    timestamps.

    Args:
        connection: Active PostgreSQL database connection.
        bank_batch_id: Identifier of the BANK ingestion batch.
        payment_batch_id: Identifier of the PAYMENT ingestion batch.

    Raises:
        TypeError: If either batch ID is not an integer or is a boolean.
        ValueError: If the IDs are non-positive, identical, missing,
            assigned to incorrect source systems or reference batches
            that are incomplete or missing completion timestamps.
    """
    if not(isinstance(bank_batch_id,int) and isinstance(payment_batch_id,int)):
        raise TypeError("Batch_id's provided are not int")
    if (isinstance(bank_batch_id,bool) or isinstance(payment_batch_id,bool)):
        raise TypeError("Batch_id's provided are bool")
    if(bank_batch_id <= 0 or payment_batch_id <= 0):
        raise ValueError("Batch_ids's must be greater than zero")
    if(bank_batch_id == payment_batch_id):
        raise ValueError("Bank and Payment batch_ids are the same.")


    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
            batch_id,
            source_system,
            status,
            completed_at
            FROM ingestion_batches
            WHERE batch_id in (%s,%s)
            """,
            (
                bank_batch_id, payment_batch_id
            )
        )
        result = cursor.fetchall()
    bank_batch = None
    payment_batch = None

    for batch in result:
        if(batch[0] == bank_batch_id):
            bank_batch = batch
        if(batch[0] == payment_batch_id):
            payment_batch = batch

    if(bank_batch is None):
        raise ValueError("Bank Batch Missing")
    if(payment_batch is None):
        raise ValueError("Payment Batch Missing")
    if (bank_batch[1] != 'BANK'):
        raise ValueError("BANK batch_id does not belong to BANK source_system")
    if (payment_batch[1] != 'PAYMENT'):
        raise ValueError("PAYMENT batch_id does not belong to PAYMENT source_system")
    if(payment_batch[2] != 'COMPLETED' or bank_batch[2] != 'COMPLETED'):
        raise ValueError(f"Batch's not Completed, PAYMENT batch_id:{payment_batch[0]} status = {payment_batch[2]}, BANK batch_id: {bank_batch[0]} status = {bank_batch[2]}")
    if(payment_batch[3] is None or bank_batch[3] is None):
        raise ValueError(f"completed_at timestamp is null, Payment completed_at timestamp: {payment_batch[3]}, Bank completed_at timestamp: {bank_batch[3]}")
    return None


def run_reconciliation(connection: Connection, bank_batch_id: int, payment_batch_id: int) -> list[dict]:
    """Reconcile transactions from the specified BANK and PAYMENT batches.

    Validate the batch pair and execute the parameterised reconciliation
    SQL query using the supplied batch IDs.

    The query compares accepted transactions and uses quarantine data
    to distinguish rejected records from missing transactions.

    Args:
        connection: Active PostgreSQL database connection.
        bank_batch_id: Identifier of the BANK ingestion batch.
        payment_batch_id: Identifier of the PAYMENT ingestion batch.

    Returns:
        A list of transaction-level reconciliation dictionaries containing
        source amounts, currencies, reconciliation status, status counts,
        total transactions and percentages. Financial amounts are preserved
        as Decimal values where present.

    Raises:
        TypeError: If either batch ID has an invalid type.
        ValueError: If the batch pair fails validation.
        FileNotFoundError: If the reconciliation SQL file is missing.
    """
    validate_batch_pair(connection, bank_batch_id, payment_batch_id)

    query = RECONCILIATION_SQL_PATH.read_text(encoding="utf-8")

    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            query,
            {
                "bank_batch_id":bank_batch_id,
                "payment_batch_id":payment_batch_id
                }
        )
        result = cursor.fetchall()
        return result


def build_reconciliation_reports(results: list[dict]) -> dict:
    """Build reconciliation reports from existing query results.

    Construct three reports without executing additional database queries.
    The summary contains one entry per reconciliation status, ordered by
    descending status count and then ascending status name.

    Empty input produces three empty reports.

    Args:
        results: Transaction-level reconciliation results containing
            classifications and aggregate values calculated by SQL.

    Returns:
        A dictionary containing:
            detailed_report: All transaction-level reconciliation results.
            exception_report: Transactions whose status is not MATCHED.
            summary_report: Counts and percentages for each status.
    """
    detailed_report = results
    exception_report = []
    summary_report = {}

    # build report of exceptions
    for transaction in results:
        if transaction['reconciliation_status'] != 'MATCHED':
            exception_report.append(transaction)

        # build summary report
        status = transaction['reconciliation_status']
        if status not in summary_report:
            summary_report[status] = {
                'reconciliation_status':status,
                'status_count':transaction['status_count'],
                'total_transactions':transaction['total_transactions'],
                'percentage_of_total':transaction['percentage_of_total']
            }

    summary_report_list = list(summary_report.values())
    summary_report_sorted = sorted(summary_report_list,key=lambda entry:(-entry['status_count'], entry['reconciliation_status']))

    full_report = {
        'detailed_report':detailed_report,
        'exception_report':exception_report,
        'summary_report':summary_report_sorted
    }
    return full_report
