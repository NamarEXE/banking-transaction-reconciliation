from validation import validate_transaction


def validate_dataset(transactions: list[object]) -> dict:
    """Validates a list of transactions
    summarises results and preserves transactions

    Args:
        transactions: a list of objects, each representing a transaction

    Returns:
        A dictionary containing:
            total_records: Number of input records.
            valid_count: Number of schema-valid records.
            invalid_count: Number of schema-invalid records.
            invalid_records: Original records that failed validation.
    """
    valid_count = 0
    invalid_count = 0
    invalid_records = []

    for transaction in transactions:
        is_valid = validate_transaction(transaction)
        if is_valid:
            valid_count += 1
        else:
            invalid_count += 1
            invalid_records.append(transaction)

    output = {
        'total_records': len(transactions),
        'valid_count': valid_count,
        'invalid_count': invalid_count,
        'invalid_records': invalid_records
    }
    return output


def find_duplicate_transactions(transactions: list[object]) -> dict[str, int]:
    """Find Duplicates in a list of transactions
    Ignore malformed or empty identifiers.

    Args:
        transactions: a list of objects, each representing a transaction

    Returns:
        dictionary of duplicates as {transaction_id: count_of_occurrences}
    """
    transaction_id_counts = {}
    duplicate_counts = {}

    for transaction in transactions:
        if not isinstance(transaction, dict):
            continue

        transaction_id = transaction.get('transaction_id')

        if not isinstance(transaction_id, str):
            continue
        if not transaction_id.strip():
            continue

        if transaction_id in transaction_id_counts:
            transaction_id_counts[transaction_id] += 1
        else:
            transaction_id_counts[transaction_id] = 1

    for transaction_id in transaction_id_counts:
        if transaction_id_counts[transaction_id] > 1:
            duplicate_counts[transaction_id] = transaction_id_counts[transaction_id]

    return duplicate_counts


def analyse_data_quality(transactions: list[object], source_name: str) -> dict:
    """Combine validation and duplicate detection results.
    Include the source system.
    a schema-valid transaction can still be duplicated.

    Args:
        transactions: a list of objects, each representing a transaction
        source_name: the source_system of the transactions

    Returns:
        a dictionary containing:
            source: source system name
            total_records: number of input records
            valid_count: number of valid records
            invalid_count: number of invalid records
            invalid_records: original invalid records
            duplicate_ids: a dictionary of duplicate transaction_id and count of duplicates
    """
    validation = validate_dataset(transactions)
    duplicates = find_duplicate_transactions(transactions)

    output = {
        "source": source_name,
        "total_records": validation['total_records'],
        "valid_count": validation['valid_count'],
        "invalid_count": validation['invalid_count'],
        "invalid_records": validation['invalid_records'],
        "duplicate_ids": duplicates
    }
    return output
