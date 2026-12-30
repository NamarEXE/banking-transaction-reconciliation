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

# decode snapshot csv and create a stream of text to pass to csv.dictreader()
# parse all rows from reader to transactions_lists and return
def parse_bank_snapshot(snapshot):

    transactions_list = []
    text = snapshot.decode("utf-8")
    stream = io.StringIO(text, newline='')
    reader = csv.DictReader(stream)

    if reader.fieldnames is None:
        raise ValueError("column names in csv Empty")

    # validate all column headers are as expected:
    if (set(reader.fieldnames) != EXPECTED_BANK_HEADERS or len(reader.fieldnames)!=len(EXPECTED_BANK_HEADERS)):
        raise ValueError("column names in csv not as expected")

    for row in reader:
        transactions_list.append(row)

    return transactions_list

# parse json snapshot. decode snapshot to text and pass it to json.loads() to get a list of transactions to return.
def parse_payment_snapshot(snapshot):

    text = snapshot.decode('utf-8')

    transactions = json.loads(text)
    # check top level of json is a list
    if not (isinstance(transactions,list)):
        raise ValueError('json not a list')

    return transactions
