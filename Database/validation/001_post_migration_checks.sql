BEGIN;

-- valid STARTED batch
INSERT INTO public.ingestion_batches(source_system, source_filename, source_sha256, status, total_records, accepted_count, quarantined_count, started_at, completed_at) VALUES
(
'BANK',
'test_started.csv',
repeat('a', 64),
'STARTED',
100,
Default,
Default,
Default,
Default
)

RETURNING *;


-- valid COMPLETED batch
INSERT INTO public.ingestion_batches(source_system, source_filename, source_sha256, status, total_records, accepted_count, quarantined_count, started_at, completed_at) VALUES
(
'PAYMENT',
'test_completed.json',
repeat('b', 64),
'COMPLETED',
100,
98,
2,
clock_timestamp(),
clock_timestamp()
)

RETURNING *;


-- valid EMPTY batch
INSERT INTO public.ingestion_batches(source_system, source_filename, source_sha256, status, total_records, accepted_count, quarantined_count, completed_at) VALUES
(
'BANK',
'test_empty.csv',
repeat('c', 64),
'COMPLETED',
0,
0,
0,
clock_timestamp()
)

RETURNING *;

ROLLBACK;