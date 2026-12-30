import csv
import json
import io
from source_snapshot import read_source_snapshot

EXPECTED_BANK_HEADERS = {
    'transaction_id',
    'account_id',
    'transaction_date',
    'amount',
    'currency',
    'transaction_type',
    'status'
}


##wrapper function takes filepath and passes it to read_source_snapshot, the snapshot is then parsed into a list of dictionaries for each bank_transactions
def ingest_bank_transactions(filepath):
    try:
        snapshot = read_source_snapshot(filepath)
        bank_transactions = parse_bank_snapshot(snapshot)
        return bank_transactions

    except FileNotFoundError:
        print(f"File not found: {filepath}")
        raise
        

##ingest payments file data from json file
def ingest_payment_transactions(filepath):

    try:
        snapshot = read_source_snapshot(filepath)
        payment_transactions = parse_payment_snapshot(snapshot)
        return payment_transactions

    except FileNotFoundError:
        print(f"File not found: {filepath}")
        raise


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
