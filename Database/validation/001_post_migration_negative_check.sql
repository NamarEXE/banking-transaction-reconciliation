BEGIN;

-- INVALID SOURCE TEST
SAVEPOINT test_invalid_source;

INSERT INTO public.ingestion_batches (
    source_system,
    source_filename,
    source_sha256,
    status,
    total_records
)
VALUES (
    'UNKNOWN',
    'test_invalid_source.csv',
    repeat('d', 64),
    'STARTED',
    100
);

ROLLBACK TO SAVEPOINT test_invalid_source;

RELEASE SAVEPOINT test_invalid_source;



-- FAILED STATUS TEST
SAVEPOINT test_invalid_status;

INSERT INTO public.ingestion_batches (
    source_system,
    source_filename,
    source_sha256,
    status,
    total_records,
    accepted_count,
    quarantined_count,
    completed_at
)
VALUES (
    'PAYMENT',
    'test_source.csv',
    repeat('d', 64),
    'FAILED',
    100,
    DEFAULT,
    DEFAULT,
    clock_timestamp()
);

ROLLBACK TO SAVEPOINT test_invalid_status;

RELEASE SAVEPOINT test_invalid_status;


--NULL FILE HASH TEST
SAVEPOINT test_null_hash;

INSERT INTO public.ingestion_batches (
    source_system,
    source_filename,
    source_sha256,
    status,
    total_records,
    accepted_count,
    quarantined_count,
    completed_at
)
VALUES (
    'PAYMENT',
    'test_source.csv',
    NULL,
    'COMPLETED',
    100,
    98,
    2,
    clock_timestamp()
);

ROLLBACK TO SAVEPOINT test_null_hash;

RELEASE SAVEPOINT test_null_hash;


--63 character FILE HASH TEST
SAVEPOINT test_63_char_hash;

INSERT INTO public.ingestion_batches (
    source_system,
    source_filename,
    source_sha256,
    status,
    total_records,
    accepted_count,
    quarantined_count,
    completed_at
)
VALUES (
    'PAYMENT',
    'test_source.csv',
    repeat('d', 63),
    'COMPLETED',
    100,
    98,
    2,
    clock_timestamp()
);

ROLLBACK TO SAVEPOINT test_63_char_hash;

RELEASE SAVEPOINT test_63_char_hash;


--64 NON HEXADECIMAL CHARACTERS FILE HASH TEST
SAVEPOINT test_non_hexadecimal_char_hash;

INSERT INTO public.ingestion_batches (
    source_system,
    source_filename,
    source_sha256,
    status,
    total_records,
    accepted_count,
    quarantined_count,
    completed_at
)
VALUES (
    'PAYMENT',
    'test_source.csv',
    repeat('g', 64),
    'COMPLETED',
    100,
    98,
    2,
    clock_timestamp()
);

ROLLBACK TO SAVEPOINT test_non_hexadecimal_char_hash;
RELEASE SAVEPOINT test_non_hexadecimal_char_hash;



--NEGATIVE total_records TEST
SAVEPOINT test_negative_total;

INSERT INTO public.ingestion_batches (
    source_system,
    source_filename,
    source_sha256,
    status,
    total_records,
    accepted_count,
    quarantined_count,
    completed_at
)
VALUES (
    'PAYMENT',
    'test_source.csv',
    repeat('d', 64),
    'STARTED',
    -2,
    DEFAULT,
    DEFAULT,
    DEFAULT
);

ROLLBACK TO SAVEPOINT test_negative_total;
RELEASE SAVEPOINT test_negative_total;



--NEGATIVE accepted_count TEST
SAVEPOINT test_negative_accepted_count;

INSERT INTO public.ingestion_batches (
    source_system,
    source_filename,
    source_sha256,
    status,
    total_records,
    accepted_count,
    quarantined_count,
    completed_at
)
VALUES (
    'PAYMENT',
    'test_source.csv',
    repeat('e', 64),
    'COMPLETED',
    100,
    -2,
    102,
    clock_timestamp()
);

ROLLBACK TO SAVEPOINT test_negative_accepted_count;
RELEASE SAVEPOINT test_negative_accepted_count;


--NEGATIVE quarantined_count TEST
SAVEPOINT test_negative_quarantined_count;

INSERT INTO public.ingestion_batches (
    source_system,
    source_filename,
    source_sha256,
    status,
    total_records,
    accepted_count,
    quarantined_count,
    completed_at
)
VALUES (
    'PAYMENT',
    'test_source.csv',
    repeat('e', 64),
    'COMPLETED',
    100,
    103,
    -3,
    clock_timestamp()
);

ROLLBACK TO SAVEPOINT test_negative_quarantined_count;
RELEASE SAVEPOINT test_negative_quarantined_count;




--STARTED status with completion timestamp TEST
SAVEPOINT test_started_completed_at;

INSERT INTO public.ingestion_batches (
    source_system,
    source_filename,
    source_sha256,
    status,
    total_records,
    accepted_count,
    quarantined_count,
    completed_at
)
VALUES (
    'PAYMENT',
    'test_source.csv',
    repeat('e', 64),
    'STARTED',
    100,
    DEFAULT,
    DEFAULT,
    clock_timestamp()
);

ROLLBACK TO SAVEPOINT test_started_completed_at;
RELEASE SAVEPOINT test_started_completed_at;


--COMPLETED without completed_at timestamp TEST
SAVEPOINT test_completed_without_completed_at;

INSERT INTO public.ingestion_batches (
    source_system,
    source_filename,
    source_sha256,
    status,
    total_records,
    accepted_count,
    quarantined_count
)
VALUES (
    'PAYMENT',
    'test_source.csv',
    repeat('e', 64),
    'COMPLETED',
    100,
    95,
    5
);

ROLLBACK TO SAVEPOINT test_completed_without_completed_at;
RELEASE SAVEPOINT test_completed_without_completed_at;


--completed_at < started_at TEST
SAVEPOINT test_completed_before_started;

INSERT INTO public.ingestion_batches (
    source_system,
    source_filename,
    source_sha256,
    status,
    total_records,
    accepted_count,
    quarantined_count,
    completed_at
)
VALUES (
    'PAYMENT',
    'test_source.csv',
    repeat('e', 64),
    'COMPLETED',
    100,
    90,
    10,
    clock_timestamp() - interval '1 hour'
);

ROLLBACK TO SAVEPOINT test_completed_before_started;
RELEASE SAVEPOINT test_completed_before_started;


--mismatched counts when completed TEST
SAVEPOINT test_completed_mismatch_totals;

INSERT INTO public.ingestion_batches (
    source_system,
    source_filename,
    source_sha256,
    status,
    total_records,
    accepted_count,
    quarantined_count,
    completed_at
)
VALUES (
    'PAYMENT',
    'test_source.csv',
    repeat('e', 64),
    'COMPLETED',
    100,
    90,
    2,
    clock_timestamp()
);

ROLLBACK TO SAVEPOINT test_completed_mismatch_totals;
RELEASE SAVEPOINT test_completed_mismatch_totals;




--started with accepted_count TEST
SAVEPOINT test_started_accepted;

INSERT INTO public.ingestion_batches (
    source_system,
    source_filename,
    source_sha256,
    status,
    total_records,
    accepted_count,
    quarantined_count,
    completed_at
)
VALUES (
    'PAYMENT',
    'test_source.csv',
    repeat('e', 64),
    'STARTED',
    100,
    100,
    DEFAULT,
    DEFAULT
);

ROLLBACK TO SAVEPOINT test_started_accepted;
RELEASE SAVEPOINT test_started_accepted;



--started with quarantined_count TEST
SAVEPOINT test_started_quarantined;

INSERT INTO public.ingestion_batches (
    source_system,
    source_filename,
    source_sha256,
    status,
    total_records,
    accepted_count,
    quarantined_count,
    completed_at
)
VALUES (
    'PAYMENT',
    'test_source.csv',
    repeat('e', 64),
    'STARTED',
    100,
    DEFAULT,
    100,
    DEFAULT
);

ROLLBACK TO SAVEPOINT test_started_quarantined;
RELEASE SAVEPOINT test_started_quarantined;


--UPPERCASE HEXADECIMAL HASH TEST
SAVEPOINT test_uppercase_hash;

INSERT INTO public.ingestion_batches (
    source_system,
    source_filename,
    source_sha256,
    status,
    total_records,
    accepted_count,
    quarantined_count,
    completed_at
)
VALUES (
    'PAYMENT',
    'test_source.csv',
    repeat('A', 64),
    'COMPLETED',
    100,
    99,
    1,
    clock_timestamp()
);

ROLLBACK TO SAVEPOINT test_uppercase_hash;
RELEASE SAVEPOINT test_uppercase_hash;



-- Verify no invalid records remain
SELECT COUNT(*)
FROM public.ingestion_batches;

ROLLBACK;

-- Verify original database state
SELECT COUNT(*)
FROM public.ingestion_batches;