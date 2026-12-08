-- Wiremit transfers schema. This file is the source of truth for the database.

CREATE TABLE customers (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name  VARCHAR(100) NOT NULL,
    email      VARCHAR(255) NOT NULL UNIQUE,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE recipients (
    id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id  BIGINT       NOT NULL REFERENCES customers (id),
    full_name    VARCHAR(100) NOT NULL,
    phone_number VARCHAR(20)  NOT NULL,
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT now(),
    -- Exists only so transfers can reference the (recipient, customer) pair.
    CONSTRAINT recipients_id_customer_unique UNIQUE (id, customer_id)
);

CREATE TABLE transfers (
    id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id  BIGINT         NOT NULL REFERENCES customers (id),
    recipient_id BIGINT         NOT NULL,
    amount       NUMERIC(12, 2) NOT NULL,
    fee          NUMERIC(12, 2) NOT NULL,
    total        NUMERIC(12, 2) NOT NULL,
    status       VARCHAR(20)    NOT NULL DEFAULT 'PENDING',
    created_at   TIMESTAMPTZ    NOT NULL DEFAULT now(),

    -- The database itself refuses a transfer to another customer's recipient.
    -- The API checks this first to give a clear message; this is the safety net.
    CONSTRAINT transfers_recipient_owner_fk
        FOREIGN KEY (recipient_id, customer_id) REFERENCES recipients (id, customer_id),
    CONSTRAINT transfers_amount_range CHECK (amount BETWEEN 10 AND 1000),
    CONSTRAINT transfers_fee_minimum  CHECK (fee >= 2),
    CONSTRAINT transfers_total_matches CHECK (total = amount + fee),
    -- A CHECK is simpler to explain and change than a Postgres ENUM type.
    CONSTRAINT transfers_status_valid CHECK (status IN ('PENDING', 'PAID', 'FAILED', 'CANCELLED'))
);

-- Serves the customer history endpoint (filter by customer, newest first).
CREATE INDEX transfers_customer_created_idx ON transfers (customer_id, created_at DESC);

-- Small partial index for the "stale pending transfers" query.
CREATE INDEX transfers_pending_created_idx ON transfers (created_at) WHERE status = 'PENDING';
