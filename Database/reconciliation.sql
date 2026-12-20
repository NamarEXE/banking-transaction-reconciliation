-- mismatch in transactions query
with bank_transactions as (
    SELECT transaction_id, amount, currency from transactions where batch_id = 119
),

payment_transactions as (
    SELECT transaction_id, amount, currency from transactions where batch_id = 121
)

select 
COALESCE(b.transaction_id,p.transaction_id) as transaction_id,
b.amount as bank_amount, 
p.amount as payment_amount,
b.currency as bank_currency, 
p.currency as payment_currency,
CASE
    WHEN p.transaction_id is null THEN 'MISSING_IN_PAYMENT'
    WHEN b.transaction_id is null THEN 'MISSING_IN_BANK'
END as reconciliation_status
from bank_transactions b
FULL outer join payment_transactions p on b.transaction_id = p.transaction_id
where b.transaction_id is null or p.transaction_id is null
order by transaction_id asc
; 



-- mismatching amounts or currency query
with bank_transactions as (
    SELECT transaction_id, amount, currency from transactions where batch_id = 119
),

payment_transactions as (
    SELECT transaction_id, amount, currency from transactions where batch_id = 121
)

select 
b.transaction_id as transaction_id,
b.amount as bank_amount, 
p.amount as payment_amount,
b.currency as bank_currency, 
p.currency as payment_currency,
CASE
    WHEN p.amount != b.amount AND b.currency != p.currency THEN 'MULTIPLE_MISMATCHES'
    WHEN p.amount != b.amount THEN 'AMOUNT_MISMATCH'
    WHEN b.currency != p.currency THEN 'CURRENCY_MISMATCH'
END as reconciliation_status
from bank_transactions b
inner join payment_transactions p on b.transaction_id = p.transaction_id
where
p.amount != b.amount or b.currency != p.currency
order by transaction_id asc
; 







-- full  reconciliation summary with quarantine check
with bank_transactions as (
    SELECT transaction_id, amount, currency from transactions where batch_id = 119
),

payment_transactions as (
    SELECT transaction_id, amount, currency from transactions where batch_id = 121
),

bank_quarantine AS (
    SELECT DISTINCT transaction_id
    FROM quarantine_records
    WHERE batch_id = 119
),

payment_quarantine AS (
    SELECT DISTINCT transaction_id
    FROM quarantine_records
    WHERE batch_id = 121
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


summary as (select count(*) as count,reconciliation_status from classification
group by reconciliation_status
),

totalcount as (SELECT sum(count) as total from summary)



select 
t.total as total_transactions,
s.count as transaction_count,
ROUND(((s.count/NULLIF(t.total,0))*100),2) as percentage_of_total,
s.reconciliation_status 
from summary s
cross join totalcount t
-- WHERE s.reconciliation_status = 'MATCHED'
order by transaction_count desc
;



-- SELECT
--     transaction_id,
--     reconciliation_status
-- FROM classification
-- WHERE transaction_id IN (
--     'TX00001',
--     'TX00002',
--     'TX00003',
--     'TX00004',
--     'TX00005',
--     'TX00006'
-- )
-- ORDER BY transaction_id;