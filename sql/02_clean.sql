-- CLEAN layer: every raw row gets exactly one line_type.
-- We label rows instead of deleting them, so every exclusion can be counted.
CREATE SCHEMA IF NOT EXISTS clean;

DROP TABLE IF EXISTS clean.transactions CASCADE;

CREATE TABLE clean.transactions AS
WITH second_sheet AS (
    -- The two sheets can cover some of the same days. Find where sheet 2 starts.
    SELECT MIN(invoice_date) AS starts_at
    FROM raw.transactions
    WHERE source_sheet = 2
),
marked AS (
    SELECT
        r.*,
        (r.source_sheet = 1 AND r.invoice_date >= s.starts_at) AS is_overlap,
        ROW_NUMBER() OVER (
            PARTITION BY r.source_sheet, r.invoice, r.stock_code, r.description,
                         r.quantity, r.invoice_date, r.price, r.customer_id, r.country
            ORDER BY r.row_id
        ) AS copy_number
    FROM raw.transactions r
    CROSS JOIN second_sheet s
)
SELECT
    row_id,
    invoice,
    UPPER(TRIM(stock_code))             AS stock_code,
    NULLIF(TRIM(description), '')       AS description,
    quantity,
    invoice_date,
    price,
    customer_id,
    TRIM(country)                       AS country,
    quantity * price                    AS line_total,
    -- CASE stops at the first match, so the order of these rules matters.
    CASE
        WHEN is_overlap                                    THEN 'sheet_overlap'
        WHEN copy_number > 1                               THEN 'duplicate_line'
        WHEN invoice ILIKE 'A%'                            THEN 'accounting_adjustment'
        -- Products have five digits plus optional letters. DCGS..., SP... and PADS are
        -- also real products, found by reading the list of excluded codes.
        WHEN TRIM(stock_code) !~* '^([0-9]{5}[a-z]*|DCGS.+|SP[0-9]+|PADS)$' THEN 'non_product'
        WHEN invoice ILIKE 'C%'                            THEN 'cancellation'
        WHEN quantity <= 0 OR price <= 0                   THEN 'invalid_amount'
        ELSE 'sale'
    END                                 AS line_type
FROM marked;

ALTER TABLE clean.transactions ADD PRIMARY KEY (row_id);
CREATE INDEX ON clean.transactions (customer_id, invoice_date);

-- Views used by all later analysis.
CREATE VIEW clean.sales AS
SELECT * FROM clean.transactions WHERE line_type = 'sale';

-- Customer analysis needs to know who bought, so it uses this narrower view.
CREATE VIEW clean.customer_sales AS
SELECT * FROM clean.sales WHERE customer_id IS NOT NULL;
