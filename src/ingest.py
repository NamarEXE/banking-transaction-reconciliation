import csv
import json

EXPECTED_BANK_HEADERS = {
    'transaction_id',
    'account_id',
    'transaction_date',
    'amount',
    'currency',
    'transaction_type',
    'status'
}

##ingest bank transactions file data from csv file
def ingest_bank_transactions(filepath):

    transactions_list = []

    try:
        with open(filepath, mode='r', newline='', encoding='utf-8') as file:
            reader = csv.DictReader(file)

            if reader.fieldnames is None:
                raise ValueError("column names in csv Empty")

            if (set(reader.fieldnames) != EXPECTED_BANK_HEADERS or len(reader.fieldnames)!=len(EXPECTED_BANK_HEADERS)):
                raise ValueError("column names in csv not as expected")

            for row in reader:
                transactions_list.append(row)
        return transactions_list

    except FileNotFoundError:
        print(f"File not found: {filepath}")
        raise
        

##ingest payments file data from json file
def ingest_payment_transactions(filepath):

    try:
        with open(filepath,mode='r',encoding='utf-8') as file:
            transactions = json.load(file)

            if not (isinstance(transactions,list)):
                raise ValueError('JSON does not hold a list')
            return transactions

    except FileNotFoundError:
        print(f"File not found: {filepath}")
        raise



# main for testing, actual functions used in pipeline.py
if __name__ == "__main__":

    bank_transactions = ingest_bank_transactions("data/raw/bank_transactions.csv")

    payment_transactions = ingest_payment_transactions(
        "data/raw/payment_transactions.json"
    )

    print(f"Bank records ingested: {len(bank_transactions)}")
    print(f"Payment records ingested: {len(payment_transactions)}")

    print("\nFirst bank transaction:")
    print(bank_transactions[0])

    print("\nFirst payment transaction:")
    print(payment_transactions[0])