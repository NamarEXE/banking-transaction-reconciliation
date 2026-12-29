-- check invalid records prior to migration incase any records do not meet the new schema checks
select batch_id,
source_system,
status,
total_records,
accepted_count,
quarantined_count,
started_at,
completed_at,
source_sha256
from ingestion_batches
WHERE
source_sha256 is NULL
or
source_sha256 !~ '^[a-f0-9]{64}$'
or
status not in ('COMPLETED','STARTED')
or
(status = 'STARTED' and completed_at is not NULL)
or
(status = 'COMPLETED' and completed_at is NULL)
or
started_at > completed_at
or
status = 'STARTED' and (accepted_count != 0 or quarantined_count != 0)
or
status = 'COMPLETED' and (total_records != (CAST(accepted_count as BIGINT)+quarantined_count))
;

-- establish counts prior to migration:
SELECT
    (SELECT COUNT(*) FROM ingestion_batches)
        AS ingestion_batches,
    (SELECT COUNT(*) FROM transactions)
        AS accepted_transactions,
    (SELECT COUNT(*) FROM quarantine_records)
        AS quarantined_transactions;
