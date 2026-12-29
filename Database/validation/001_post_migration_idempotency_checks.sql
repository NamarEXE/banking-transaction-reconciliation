BEGIN;

--insert valid COMPLETED batch
-- no error expected
INSERT INTO public.ingestion_batches(source_system, source_filename, source_sha256, status, total_records, accepted_count, quarantined_count, started_at, completed_at) VALUES
(
'BANK',
'test_initial_insert.json',
repeat('a', 64),
'COMPLETED',
100,
98,
2,
clock_timestamp() - INTERVAL'1 second',
clock_timestamp()
)

RETURNING *;

SAVEPOINT initial_insert;

-- insert same record again with different filename
-- error expected
INSERT INTO public.ingestion_batches(source_system, source_filename, source_sha256, status, total_records, accepted_count, quarantined_count, started_at, completed_at) VALUES
(
'BANK',
'test_duplicate_insert.json',
repeat('a', 64),
'COMPLETED',
100,
98,
2,
clock_timestamp() - INTERVAL'1 second',
clock_timestamp()
);

ROLLBACK TO SAVEPOINT initial_insert;
RELEASE SAVEPOINT initial_insert;



-- insert same record again with different source
-- no error expected
INSERT INTO public.ingestion_batches(source_system, source_filename, source_sha256, status, total_records, accepted_count, quarantined_count, started_at, completed_at) VALUES
(
'PAYMENT',
'test_duplicate_insert.json',
repeat('a', 64),
'COMPLETED',
100,
98,
2,
clock_timestamp() - INTERVAL'1 second',
clock_timestamp()
);



-- insert new hash same source system
-- no error expected
INSERT INTO public.ingestion_batches(source_system, source_filename, source_sha256, status, total_records, accepted_count, quarantined_count, started_at, completed_at) VALUES
(
'PAYMENT',
'test_duplicate_insert.json',
repeat('c', 64),
'COMPLETED',
100,
98,
2,
clock_timestamp() - INTERVAL'1 second',
clock_timestamp()
);


-- DUPLICATE STARTED BATCH TEST
-- no error expected
INSERT INTO public.ingestion_batches(source_system, source_filename, source_sha256, status, total_records, accepted_count, quarantined_count, started_at, completed_at) VALUES
(
'BANK',
'test_concurrent.csv',
repeat('a', 64),
'STARTED',
100,
DEFAULT,
DEFAULT,
clock_timestamp() - INTERVAL'1 second',
DEFAULT
);



SAVEPOINT inserted_started_batch;


UPDATE public.ingestion_batches
SET
status = 'COMPLETED',
accepted_count = 98,
quarantined_count = 2,
completed_at = clock_timestamp()
WHERE
source_filename = 'test_concurrent.csv'
and
source_system = 'BANK'
and
source_sha256=repeat('a', 64)
and
status = 'STARTED'
;


ROLLBACK TO SAVEPOINT inserted_started_batch;
RELEASE SAVEPOINT inserted_started_batch;

SELECT COUNT(*)
FROM public.ingestion_batches;
ROLLBACK;

SELECT COUNT(*)
FROM public.ingestion_batches;