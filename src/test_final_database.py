import json

from db_loader import load_source_with_recovery, get_connection


with open("data/processed/bank_accepted.json", encoding="utf-8") as file:
    bank_accepted = json.load(file)

with open("data/processed/bank_quarantine.json", encoding="utf-8") as file:
    bank_quarantined = json.load(file)

with open("data/processed/payment_accepted.json", encoding="utf-8") as file:
    payment_accepted = json.load(file)

with open("data/processed/payment_quarantine.json", encoding="utf-8") as file:
    payment_quarantined = json.load(file)




bank_batch_id = load_source_with_recovery(
    "BANK",
    "bank_transactions.csv",
    "data/raw/bank_transactions.csv",
    bank_accepted,
    bank_quarantined,
    100
)

payment_batch_id = load_source_with_recovery(
    "PAYMENT",
    "payment_transactions.json",
    "data/raw/payment_transactions.json",
    payment_accepted,
    payment_quarantined,
    99
)