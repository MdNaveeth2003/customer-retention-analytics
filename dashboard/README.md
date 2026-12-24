# Dashboard

`customer_retention.pbix` opens in Power BI Desktop. `customer_retention.pdf` shows the same pages without it.

It imports three tables from PostgreSQL: `analytics.customer_segments`, `analytics.cohort_retention` and `analytics.retention_curve`.

## Measures (DAX)

```text
Customers = COUNTROWS(customer_segments)

Net Spend = SUM(customer_segments[net_spend])

At Risk Customers = CALCULATE([Customers], customer_segments[segment] = "High value, at risk")

Revenue at Risk = CALCULATE(SUM(customer_segments[last_year_spend]), customer_segments[segment] = "High value, at risk")

Champion Share = DIVIDE(CALCULATE([Net Spend], customer_segments[segment] = "Champion"), [Net Spend])

Share of Customers = DIVIDE([Customers], CALCULATE([Customers], ALL(customer_segments)))

Share of Spend = DIVIDE([Net Spend], CALCULATE([Net Spend], ALL(customer_segments)))

Top 20 Spend = CALCULATE(SUM(customer_segments[last_year_spend]), TOPN(20, FILTER(ALL(customer_segments), customer_segments[segment] = "High value, at risk"), customer_segments[last_year_spend]))

New Customers = CALCULATE(SUM(cohort_retention[cohort_customers]), cohort_retention[month_number] = 0, KEEPFILTERS(cohort_retention[cohort_month] >= DATE(2010, 1, 1)))
```
