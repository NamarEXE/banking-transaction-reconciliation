from pathlib import Path
from psycopg.rows import dict_row

def validate_batch_pair(connection, bank_batch_id: int, payment_batch_id: int) -> None:
    '''
    Validates the 2 input batches are valid for reconciliation.
    returns None when its valid otherwise raises a Exceptions.
    '''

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

def run_reconciliation(connection, bank_batch_id: int, payment_batch_id:int) -> list[dict]:
    '''
    validate the batch_ids provided.
    and run reconciliation.sql to compare batch data
    return results of reconciliation as list[dict]
    '''
    validate_batch_pair(connection, bank_batch_id, payment_batch_id)

    root=Path(__file__).resolve().parent.parent

    sql_path = Path("database/reconciliation.sql")
    full_path = root / sql_path
    query = full_path.read_text(encoding="utf-8")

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


def build_reconciliation_reports(results:list[dict]) -> dict:
    '''
    takes results of reconciation and builds 3 reports from it:
    detailed_report: includes all transactions and there reconciliation_status and the window function totals,
    exception_report: includes all transaction where reconciliation_status is not MATCHED, it also includes the window function totals,
    summary_report: includes the different_reconciliation_status values and the window functions for them such as status_count, total_transactions and percentage_of_total.
    '''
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
            summary_report[status] = {'reconciliation_status':status,
                                'status_count':transaction['status_count'],
                                'total_transactions':transaction['total_transactions'],
                                'percentage_of_total':transaction['percentage_of_total']
                                }

    summary_report_list = list(summary_report.values())
    summary_report_sorted = sorted(summary_report_list,key=lambda entry:(-entry['status_count'], entry['reconciliation_status']))

    full_report = {'detailed_report':detailed_report,
                   'exception_report':exception_report,
                   'summary_report':summary_report_sorted
                   }
    return full_report