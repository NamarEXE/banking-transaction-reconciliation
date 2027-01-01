import csv
import json
import io


EXPECTED_BANK_HEADERS = {
    'transaction_id',
    'account_id',
    'transaction_date',
    'amount',
    'currency',
    'transaction_type',
    'status'
}


def parse_bank_snapshot(snapshot: bytes) -> list[dict]:
    """Parse a UTF-8 encoded bank CSV snapshot.

    Args:
        snapshot: Original source file contents as bytes.

    Returns:
        A list of dictionaries representing bank transactions.

    Raises:
        UnicodeDecodeError: If the snapshot is not valid UTF-8.
        ValueError: If CSV headers are missing, duplicated or unexpected.
    """
    transactions_list = []
    text = snapshot.decode("utf-8")
    stream = io.StringIO(text, newline='')
    reader = csv.DictReader(stream)

    if reader.fieldnames is None:
        raise ValueError("column names in csv Empty")

    # validate all column headers are as expected:
    if (
        set(reader.fieldnames) != EXPECTED_BANK_HEADERS
        or len(reader.fieldnames) != len(EXPECTED_BANK_HEADERS)
    ):
        raise ValueError("column names in csv not as expected")

    for row in reader:
        transactions_list.append(row)

    return transactions_list


def parse_payment_snapshot(snapshot: bytes) -> list[object]:
    """Parse a UTF-8 encoded payment JSON snapshot.

    Individual records are preserved for downstream validation
    and quarantine processing.

    Args:
        snapshot: Original JSON file contents as bytes.

    Returns:
        A list containing the original JSON array elements.

    Raises:
        UnicodeDecodeError: If the snapshot is not valid UTF-8.
        json.JSONDecodeError: If the JSON document is malformed.
        ValueError: If the top-level JSON structure is not an array.
    """
    text = snapshot.decode('utf-8')

    transactions = json.loads(text)

    if not (isinstance(transactions, list)):
        raise ValueError('json not a list')

    return transactions
