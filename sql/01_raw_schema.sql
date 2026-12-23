-- RAW layer: an untouched copy of the workbook. Nothing is cleaned here,
-- so we can always go back and prove what the source said.
CREATE SCHEMA IF NOT EXISTS raw;

DROP TABLE IF EXISTS raw.transactions CASCADE;

CREATE TABLE raw.transactions (
    row_id        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_sheet  SMALLINT  NOT NULL,   -- 1 = 2009-2010, 2 = 2010-2011
    invoice       TEXT      NOT NULL,   -- text: some start with C or A
    stock_code    TEXT      NOT NULL,   -- text: some end in letters
    description   TEXT,
    quantity      INTEGER   NOT NULL,
    invoice_date  TIMESTAMP NOT NULL,
    price         NUMERIC   NOT NULL,   -- NUMERIC, not FLOAT, because it is money
    customer_id   INTEGER,              -- missing on some rows
    country       TEXT
);
