-- TRANSACTION to alter table
BEGIN;

-- rename constraints
ALTER TABLE public.ingestion_batches
RENAME CONSTRAINT ingestion_batches_source_system_check
TO chk_ingestion_batches_source_system;

ALTER TABLE public.ingestion_batches
RENAME CONSTRAINT ingestion_batches_total_records_check
TO chk_ingestion_batches_total_records;

ALTER TABLE public.ingestion_batches
RENAME CONSTRAINT ingestion_batches_accepted_count_check
TO chk_ingestion_batches_accepted_count;


ALTER TABLE public.ingestion_batches
RENAME CONSTRAINT ingestion_batches_quarantined_count_check
TO chk_ingestion_batches_quarantined_count;


ALTER TABLE public.ingestion_batches
RENAME CONSTRAINT ingestion_batches_check
TO chk_ingestion_batches_timestamp_order;


-- add new constraints and alter column definitions
ALTER TABLE public.ingestion_batches
-- add 4 new constraints
ADD CONSTRAINT chk_ingestion_batches_status
CHECK(status in ('STARTED','COMPLETED')),
ADD CONSTRAINT chk_ingestion_batches_lifecycle
CHECK(
    (status = 'STARTED' and completed_at is NULL)
    OR
    (status = 'COMPLETED' and completed_at is not null)
),
ADD CONSTRAINT chk_ingestion_batches_source_sha256
CHECK(
    source_sha256 ~ '^[a-f0-9]{64}$'
),
ADD CONSTRAINT chk_ingestion_batches_record_reconciliation
CHECK(
    (status = 'COMPLETED' AND (total_records = (CAST(accepted_count AS BIGINT) + quarantined_count)))
    OR
    (status = 'STARTED' AND quarantined_count = 0 and accepted_count = 0)
),
-- alter columns SET new default and not null
ALTER COLUMN started_at SET DEFAULT clock_timestamp(),
ALTER COLUMN source_sha256 SET NOT NULL
;

commit;