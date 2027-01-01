from decimal import Decimal, InvalidOperation
from datetime import datetime
import re

MAX_AMOUNT_VALUE = Decimal("9999999999999999.99")


def validate_transaction(transaction: object) -> bool:
    """Validate an individual transaction against the V1 data contract.

    Checks required fields, non-empty identifiers of up to 50 characters,
    positive finite amounts within NUMERIC(18, 2) limits with exactly
    two decimal places, YYYY-MM-DD dates and three-letter uppercase
    ASCII currency codes.

    Transactions must have COMPLETED status and PAYMENT transaction type.

    Args:
        transaction: Source record to validate, including potentially
            malformed or non-dictionary input.

    Returns:
        True if all validation rules pass, otherwise False.
    """
    if not isinstance(transaction, dict):
        return False

    required_fields = [
        'transaction_id',
        'account_id',
        'transaction_date',
        'amount',
        'currency',
        'transaction_type',
        'status'
    ]

    for field in required_fields:

        if field not in transaction:
            return False

    if isinstance(transaction['account_id'], str):

        if transaction['account_id'].strip() == '':
            return False

        if len(transaction["account_id"]) > 50:
            return False

    else:
        return False

    if isinstance(transaction['transaction_id'], str):

        if transaction['transaction_id'].strip() == '':
            return False

        if len(transaction["transaction_id"]) > 50:
            return False

    else:
        return False

    try:
        if not isinstance(transaction['amount'], str):
            return False

        amount = Decimal(transaction['amount'])

        if not amount.is_finite():
            return False

        if (
            amount <= 0
            or (amount > MAX_AMOUNT_VALUE)
            or amount.as_tuple().exponent != -2
        ):
            return False

    except (InvalidOperation, ValueError, TypeError):
        return False


    try:
        parsed_date = datetime.strptime(transaction['transaction_date'], '%Y-%m-%d')
        formatted_date = parsed_date.strftime('%Y-%m-%d')

        if (formatted_date != transaction['transaction_date']):
            return False

    except (ValueError, TypeError):
        return False

    if not isinstance(transaction['currency'], str):
        return False

    if not re.fullmatch(r"[A-Z]{3}", transaction['currency']):
        return False

    if transaction['status'] != 'COMPLETED':
        return False


    if transaction['transaction_type'] != 'PAYMENT':
        return False

    return True
