-- COHORTS: group customers by the month they first bought, then follow each group.
CREATE SCHEMA IF NOT EXISTS analytics;

DROP TABLE IF EXISTS analytics.cohort_retention CASCADE;

CREATE TABLE analytics.cohort_retention AS
WITH activity AS (
    -- One row per customer per month in which they bought something.
    SELECT DISTINCT customer_id, DATE_TRUNC('month', invoice_date)::date AS active_month
    FROM clean.customer_sales
),
first_month AS (
    SELECT customer_id, MIN(active_month) AS cohort_month
    FROM activity
    GROUP BY customer_id
),
cohort_size AS (
    SELECT cohort_month, COUNT(*) AS customers
    FROM first_month
    GROUP BY cohort_month
),
active AS (
    SELECT f.cohort_month, a.active_month, COUNT(*) AS active_customers
    FROM activity a
    JOIN first_month f USING (customer_id)
    GROUP BY f.cohort_month, a.active_month
),
data_end AS (
    SELECT MAX(invoice_date)::date AS last_day FROM clean.sales
),
calendar AS (
    -- Every cohort x every later month, so a month with no buyers shows 0 instead of vanishing.
    SELECT c.cohort_month, c.customers, m::date AS active_month,
           -- A month is complete only if the data reaches its last day.
           (m + INTERVAL '1 month' - INTERVAL '1 day')::date <= d.last_day AS is_complete_month
    FROM cohort_size c
    CROSS JOIN data_end d
    CROSS JOIN LATERAL generate_series(c.cohort_month::timestamp, d.last_day::timestamp, INTERVAL '1 month') AS m
)
SELECT
    c.cohort_month,
    c.active_month,
    ((EXTRACT(YEAR  FROM c.active_month) - EXTRACT(YEAR  FROM c.cohort_month)) * 12
    + EXTRACT(MONTH FROM c.active_month) - EXTRACT(MONTH FROM c.cohort_month))::int AS month_number,
    c.customers                                                    AS cohort_customers,
    COALESCE(a.active_customers, 0)                                AS active_customers,
    ROUND(100.0 * COALESCE(a.active_customers, 0) / c.customers, 1) AS retention_pct,
    c.is_complete_month
FROM calendar c
LEFT JOIN active a USING (cohort_month, active_month);

ALTER TABLE analytics.cohort_retention ADD PRIMARY KEY (cohort_month, month_number);

-- Average retention by months since first purchase. Bigger cohorts count for more.
CREATE VIEW analytics.retention_curve AS
SELECT month_number,
       COUNT(*)                                                        AS cohorts,
       ROUND(100.0 * SUM(active_customers) / SUM(cohort_customers), 1) AS retention_pct
FROM analytics.cohort_retention
WHERE is_complete_month
GROUP BY month_number;
