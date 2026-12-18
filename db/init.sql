CREATE TABLE IF NOT EXISTS ledger (
    id         SERIAL PRIMARY KEY,
    content    TEXT NOT NULL,
    pubkey     TEXT NOT NULL,
    signature  TEXT,
    time TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
