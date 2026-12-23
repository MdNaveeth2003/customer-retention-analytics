-- Run these one at a time in pgAdmin. Predict the answer before you run each one.

-- 1. How many rows fall under each label, and what are they worth?
SELECT line_type, COUNT(*) AS line_count, ROUND(SUM(line_total), 2) AS total_value
FROM clean.transactions
GROUP BY line_type
ORDER BY line_count DESC;

-- 2. Which codes did we treat as "not a product"? Check that none is a real product.
SELECT stock_code, MIN(description) AS example, COUNT(*) AS line_count,
       ROUND(SUM(line_total), 2) AS total_value
FROM clean.transactions
WHERE line_type = 'non_product'
GROUP BY stock_code
ORDER BY line_count DESC;

-- 3. How much sales value has no customer ID? This limits the customer analysis.
SELECT customer_id IS NULL AS missing_customer,
       COUNT(*) AS line_count,
       ROUND(SUM(line_total), 2) AS total_value,
       ROUND(100 * SUM(line_total) / SUM(SUM(line_total)) OVER (), 1) AS pct_of_value
FROM clean.sales
GROUP BY customer_id IS NULL;

-- 4. Monthly sales. The last month is incomplete, so do not read it as a drop.
SELECT DATE_TRUNC('month', invoice_date)::date AS month,
       COUNT(DISTINCT invoice) AS orders,
       ROUND(SUM(line_total), 2) AS total_value
FROM clean.sales
GROUP BY 1
ORDER BY 1;
