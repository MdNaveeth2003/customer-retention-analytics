# Customer Retention and Revenue Risk

Which good customers is a retailer losing, and how much revenue is at risk?

> **Status:** in progress. Data loading, cleaning, customer segments and cohort retention are in place and tested. The Power BI dashboard comes next.

## Data

[Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) from UCI (CC BY 4.0): transactions from a UK online gift retailer, December 2009 to December 2011. See `data/README.md`.

## How it works

```text
Excel workbook -> raw.transactions -> clean.transactions -> clean.sales -> clean.customer_sales
                  exact copy          every row labelled    valid sales    known customers only
```

Rows are labelled, never deleted, so every exclusion can be counted.

`analytics.customer_segments` then scores each customer on recency, frequency and **net** spend. Net spend matters: customer 16446 appears to have spent £168,472.50, but cancelled all except £2.90.

## Run it

Needs Python 3.11+ and PostgreSQL. Create two databases, `retail` and `retail_test`.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Put your PostgreSQL password in `.env`, download the data, then:

```bash
python -m src.load_raw
python -m src.build_clean
python -m src.checks
python -m src.build_segments
python -m src.build_cohorts
```

## Tests

`pytest` runs the pipeline on a small workbook where the right answer for every row is known. It uses `retail_test` only.

## Assumptions and limitations

- Exact repeat lines on one invoice are treated as duplicates. Some could be genuine repeat scans.
- Postage, fees, vouchers, samples and test items are not counted as product sales. The code rule was checked by hand against every excluded code.
- Customer analysis excludes sales with no customer ID.
- Recency and frequency still count orders that were later cancelled. Only spend is net.
- `last_year_spend` is what a customer spent in their last active year. It estimates revenue at risk and is not a forecast.
- The first cohort (December 2009) includes customers who were already buying before the data starts, so it looks unusually loyal.
- December 2011 stops on the 9th, so it is flagged and left out of average retention.
- Segment cut-offs are business rules chosen for this project.
