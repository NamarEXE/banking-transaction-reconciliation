-- create ingestion batches table
CREATE TABLE ingestion_batches(
    batch_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_system VARCHAR(20) NOT NULL,
    source_filename VARCHAR(255) NOT NULL,
    started_at TIMESTAMPTZ DEFAULT clock_timestamp() NOT NULL,
    completed_at TIMESTAMPTZ,
    status VARCHAR(20) NOT NULL,
    total_records INTEGER NOT NULL DEFAULT 0,
    accepted_count INTEGER NOT NULL DEFAULT 0,
    quarantined_count INTEGER NOT NULL DEFAULT 0,
    source_sha256 VARCHAR(64) NOT NULL,
    CONSTRAINT chk_ingestion_batches_source_system
    CHECK (source_system IN ('BANK', 'PAYMENT')),
    CONSTRAINT chk_ingestion_batches_total_records
    CHECK (total_records >= 0),
    CONSTRAINT chk_ingestion_batches_accepted_count
    CHECK (accepted_count >= 0),
    CONSTRAINT chk_ingestion_batches_quarantined_count
    CHECK (quarantined_count >= 0),
    CONSTRAINT chk_ingestion_batches_record_reconciliation
    CHECK(
        (status = 'COMPLETED' AND (total_records = (CAST(accepted_count AS BIGINT) + quarantined_count)))
        OR
        (status = 'STARTED' AND quarantined_count = 0 and accepted_count = 0)

    ),
    CONSTRAINT chk_ingestion_batches_timestamp_order
    CHECK (
        completed_at IS NULL
        OR completed_at >= started_at
    ),
    CONSTRAINT chk_ingestion_batches_status
    CHECK (
        status in ('STARTED','COMPLETED')
    ),
    CONSTRAINT chk_ingestion_batches_lifecycle
    CHECK(
        (status = 'STARTED' and completed_at is NULL)
        OR
        (status = 'COMPLETED' and completed_at is not null)
    ),
    CONSTRAINT chk_ingestion_batches_source_sha256
    CHECK(
        source_sha256 ~ '^[a-f0-9]{64}$'
    )
);

-- create unique index on ingestion batches to ensure same file of same source system does not reload with new batch
CREATE UNIQUE INDEX sourceFileHash
on ingestion_batches (source_system, source_sha256)
WHERE status = 'COMPLETED';


-- create transactions table
CREATE TABLE transactions(
    uniqueid BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    transaction_id VARCHAR(50) NOT NULL,
    account_id VARCHAR(50) NOT NULL,
    amount NUMERIC(18,2) NOT NULL,
    currency VARCHAR(3) NOT NULL,
    transaction_date DATE NOT NULL,
    transaction_type VARCHAR(50) NOT NULL,
    status VARCHAR(50) NOT NULL,
    batch_id BIGINT NOT NULL,
    FOREIGN KEY (batch_id) References ingestion_batches(batch_id),
    UNIQUE(batch_id,transaction_id),
    CHECK(amount>0),
    CHECK(status IN ('COMPLETED')),
    CHECK (currency ~ '^[A-Z]{3}$')
);


-- create quarantine records table
CREATE TABLE quarantine_records(
    uniqueid BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    transaction_id VARCHAR(50),
    raw_record JSONB NOT NULL,
    rejection_reasons TEXT[] NOT NULL,
    batch_id BIGINT NOT NULL,
    FOREIGN KEY(batch_id) References ingestion_batches(batch_id),
    CHECK(cardinality(rejection_reasons)>0)
);