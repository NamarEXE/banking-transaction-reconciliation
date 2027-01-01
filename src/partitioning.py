from data_quality import find_duplicate_transactions
from validation import validate_transaction


def partition_transactions(transactions: list[object], source_name: str) -> dict:
    """Partition transactions into Accepted and Quarantined records

    Provide reasons for quarantined records and preserve the rejected record
    Records will be rejected for invalid format or/and all duplicate records will be rejected
    Records may receive SCHEMA_INVALID, DUPLICATE_TRANSACTION_ID or both rejection reasons.

    Reconcile record counts

    Args:
        transactions: a list of objects, each representing a transaction
        source_name: the source system name of the transactions

    Returns:
        A dictionary containing the source name, accepted records
        and quarantined records with their original values and
        rejection reasons.

    Raises:
        RuntimeError: If accepted and quarantined record counts
            do not reconcile with the input record count.
    """
    accepted_records = []
    quarantined_records = []

    # Quarantine every occurrence of a duplicate transaction ID.
    duplicate_ids = find_duplicate_transactions(transactions).keys()

    for transaction in transactions:
        rejection_reasons = []
        if isinstance(transaction, dict):
            transaction_id = transaction.get('transaction_id')
        else:
            transaction_id = None

        if isinstance(transaction_id, str) and transaction_id.strip():
            if validate_transaction(transaction):
                if transaction_id in duplicate_ids:
                    quarantined_records.append({
                        'source': source_name,
                        'record': transaction,
                        'reasons': ['DUPLICATE_TRANSACTION_ID']
                    })
                else:
                    accepted_records.append(transaction)
            else:
                rejection_reasons.append('SCHEMA_INVALID')

                if transaction_id in duplicate_ids:
                    rejection_reasons.append('DUPLICATE_TRANSACTION_ID')

                quarantined_record = {
                    'source': source_name,
                    'record': transaction,
                    'reasons': rejection_reasons
                }
                quarantined_records.append(quarantined_record)
        else:
            quarantined_record = {
                'source': source_name,
                'record': transaction,
                'reasons': ['SCHEMA_INVALID']
            }
            quarantined_records.append(quarantined_record)

    output = {
        'source': source_name,
        'accepted_records': accepted_records,
        'quarantined_records': quarantined_records
    }

    # check accepted + quarantined = total transactions and partition worked as expected.
    if len(accepted_records) + len(quarantined_records) != len(transactions):
        raise RuntimeError(
            f"Record counts do not reconcile for source: {source_name}. "
            f"total expected: {len(transactions)}, "
            f"accepted: {len(accepted_records)}, "
            f"quarantined: {len(quarantined_records)}"
        )

    return output
