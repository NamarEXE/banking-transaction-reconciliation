BEGIN;

-- INSERT STARTED BATCH
-- no error expected
INSERT INTO public.ingestion_batches(source_system, source_filename, source_sha256, status, total_records, accepted_count, quarantined_count, started_at, completed_at) VALUES
(
'BANK',
'test_timestamp.csv',
repeat('f', 64),
'STARTED',
100,
DEFAULT,
DEFAULT,
DEFAULT,
DEFAULT
)
RETURNING *;


SELECT pg_sleep(3);


UPDATE ingestion_batches
SET status = 'COMPLETED', accepted_count=98, quarantined_count=2, completed_at = clock_timestamp()
WHERE
source_filename = 'test_timestamp.csv' and source_system = 'BANK' and source_sha256=repeat('f', 64) and status = 'STARTED';


SELECT
batch_id,
source_system,
status,
total_records,
accepted_count,
quarantined_count,
started_at,
completed_at,
completed_at - started_at as processing_duration,
EXTRACT(EPOCH FROM (completed_at - started_at)) as processing_seconds
from public.ingestion_batches;

ROLLBACK;


SELECT COUNT(*)
FROM public.ingestion_batches;