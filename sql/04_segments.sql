-- ANALYTICS layer: one row per customer, scored and placed in a segment.
CREATE SCHEMA IF NOT EXISTS analytics;

DROP TABLE IF EXISTS analytics.customer_segments CASCADE;

CREATE TABLE analytics.customer_segments AS
WITH snapshot AS (
    -- "Today" is the day after the last sale, because the data ends in 2011.
    SELECT MAX(invoice_date)::date + 1 AS today FROM clean.sales
),
purchases AS (
    SELECT customer_id,
           MIN(invoice_date)::date AS first_purchase,
           MAX(invoice_date)::date AS last_purchase,
           COUNT(DISTINCT invoice) AS frequency
    FROM clean.customer_sales
    GROUP BY customer_id
),
money AS (
    -- Cancellations are negative, so adding both types gives what the shop kept.
    SELECT t.customer_id,
           SUM(t.line_total) FILTER (WHERE t.line_type = 'sale') AS gross_spend,
           SUM(t.line_total)                                     AS net_spend,
           -- What the customer was worth in their last active year.
           COALESCE(SUM(t.line_total) FILTER (
               WHERE t.invoice_date::date > p.last_purchase - 365), 0) AS last_year_spend
    FROM clean.transactions t
    JOIN purchases p USING (customer_id)
    WHERE t.line_type IN ('sale', 'cancellation')
    GROUP BY t.customer_id
),
customers AS (
    SELECT p.*, s.today - p.last_purchase AS recency_days, s.today,
           m.gross_spend, m.net_spend, m.last_year_spend
    FROM purchases p
    JOIN money m USING (customer_id)
    CROSS JOIN snapshot s
),
scored AS (
    -- Scores run from 1 (weakest fifth) to 5 (strongest fifth).
    -- CUME_DIST gives equal customers equal scores. NTILE would split ties at random.
    SELECT customer_id,
           CEIL(CUME_DIST() OVER (ORDER BY recency_days DESC) * 5)::int AS r_score,
           CEIL(CUME_DIST() OVER (ORDER BY frequency) * 5)::int         AS f_score,
           CEIL(CUME_DIST() OVER (ORDER BY net_spend) * 5)::int         AS m_score
    FROM customers
    WHERE net_spend > 0
)
SELECT
    c.customer_id, c.first_purchase, c.last_purchase, c.recency_days, c.frequency,
    c.gross_spend, c.net_spend, c.last_year_spend,
    s.r_score, s.f_score, s.m_score,
    CASE
        WHEN c.net_spend <= 0                                   THEN 'No net spend'
        WHEN s.f_score + s.m_score >= 8 AND s.r_score <= 2      THEN 'High value, at risk'
        WHEN s.f_score + s.m_score >= 8 AND s.r_score = 3       THEN 'High value, cooling'
        WHEN s.f_score + s.m_score >= 8                         THEN 'Champion'
        WHEN c.today - c.first_purchase <= 90                   THEN 'New'
        WHEN s.r_score <= 2                                     THEN 'Lower value, inactive'
        ELSE 'Regular'
    END AS segment
FROM customers c
LEFT JOIN scored s USING (customer_id);

ALTER TABLE analytics.customer_segments ADD PRIMARY KEY (customer_id);

CREATE VIEW analytics.segment_summary AS
SELECT segment,
       COUNT(*)                                                      AS customers,
       ROUND(SUM(net_spend), 2)                                      AS net_spend,
       ROUND(100 * SUM(net_spend) / SUM(SUM(net_spend)) OVER (), 1)  AS pct_of_spend,
       ROUND(SUM(last_year_spend), 2)                                AS last_year_spend,
       ROUND(AVG(recency_days))::int                                 AS avg_days_since_purchase
FROM analytics.customer_segments
GROUP BY segment;

-- Who to contact first: valuable customers who have gone quiet, biggest first.
CREATE VIEW analytics.win_back_list AS
SELECT customer_id, last_purchase, recency_days, frequency, net_spend, last_year_spend
FROM analytics.customer_segments
WHERE segment = 'High value, at risk'
ORDER BY last_year_spend DESC;
