-- full  reconciliation with classification
with bank_transactions as (
    SELECT transaction_id, amount, currency from transactions where batch_id = %(bank_batch_id)s
),

payment_transactions as (
    SELECT transaction_id, amount, currency from transactions where batch_id = %(payment_batch_id)s
),

bank_quarantine AS (
    SELECT DISTINCT transaction_id
    FROM quarantine_records
    WHERE batch_id = %(bank_batch_id)s
),

payment_quarantine AS (
    SELECT DISTINCT transaction_id
    FROM quarantine_records
    WHERE batch_id = %(payment_batch_id)s
),



classification as (
select 
COALESCE(b.transaction_id,p.transaction_id) as transaction_id,
b.amount as bank_amount, 
p.amount as payment_amount,
b.currency as bank_currency, 
p.currency as payment_currency,
CASE
    When (p.transaction_id is null and b.transaction_id = pq.transaction_id) THEN 'QUARANTINED_IN_PAYMENT'
    When (b.transaction_id is null and p.transaction_id = bq.transaction_id) THEN 'QUARANTINED_IN_BANK'
    WHEN p.transaction_id is null THEN 'MISSING_IN_PAYMENT'
    WHEN b.transaction_id is null THEN 'MISSING_IN_BANK'
    WHEN p.amount != b.amount AND b.currency != p.currency THEN 'MULTIPLE_MISMATCHES'
    WHEN p.amount != b.amount THEN 'AMOUNT_MISMATCH'
    WHEN b.currency != p.currency THEN 'CURRENCY_MISMATCH'
    ELSE 'MATCHED'
END as reconciliation_status
from bank_transactions b
FULL outer join payment_transactions p on b.transaction_id = p.transaction_id
left join bank_quarantine bq on p.transaction_id = bq.transaction_id
left join payment_quarantine pq on b.transaction_id = pq.transaction_id
),

reconciliation_metrics as (
    SELECT 
    transaction_id, 
    bank_amount,
    payment_amount, 
    bank_currency,
    payment_currency,
    reconciliation_status,
    count(*) OVER(partition by reconciliation_status) as status_count,
    count(*) OVER() as total_transactions
    from classification
)

SELECT 
transaction_id,
bank_amount,
payment_amount,
bank_currency,
payment_currency,
reconciliation_status,
status_count,
total_transactions,
ROUND((status_count*100.0)/NULLIF(total_transactions,0),2) as percentage_of_total
from reconciliation_metrics
order by transaction_id asc;