# Customer Retention and Revenue Risk

Which good customers is a retailer losing, and what were they worth? This project answers that from over a million real transactions, using PostgreSQL, Python and Power BI.

![Dashboard overview](docs/images/overview.png)

## Findings

- **287 good customers have gone quiet.** On average they last bought 350 days ago. They spent **£934,885** in their last active year.
- **20 of them account for 39% of that money**, so the shop can start with 20 phone calls instead of a large campaign.
- **Spending is concentrated.** Champions are 23% of customers and 70% of net spend.
- **About 23 in 100 new customers buy again the next month.** The share stays between 19% and 25% over the first year.
- **New customers are falling too:** 940 in September to November 2010, and 600 in the same months of 2011.

**Recommendation:** call the top 20 at-risk customers and ask why they stopped ordering. The data shows who left, not why, so a blanket discount could miss the real problem. Then track how many order again within 90 days.

| Win-back list | Retention |
| --- | --- |
| ![Win-back list](docs/images/win-back.png) | ![Retention](docs/images/retention.png) |

## Data problems that would have changed the answer

- **Overlapping sheets.** The two yearly sheets share 22,523 rows. Adding them together would count £377,488 twice.
- **Cancelled orders.** Customer 16446 looked like the 8th biggest, at £168,472.50. After cancellations they had spent £2.90. All rankings use spend after cancellations.
- **Unusual product codes.** A simple "five digits" rule removed some real products, so every excluded code was checked by hand.

## Data

[Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) from UCI (CC BY 4.0): transactions from a UK online gift retailer, December 2009 to December 2011. The files are not stored here. See `data/README.md`.

## How it works

```text
Excel -> raw.transactions -> clean.transactions -> analytics tables -> Power BI
         exact copy          every row labelled    segments, cohorts   3 pages
```

| Step | File |
| --- | --- |
| Load the workbook unchanged | `src/load_raw.py`, `sql/01_raw_schema.sql` |
| Label sales, cancellations, duplicates and fees | `sql/02_clean.sql` |
| Compare row counts and value with the source | `src/checks.py` |
| Score recency, frequency and net spend | `sql/04_segments.sql` |
| Follow customers by month of first purchase | `sql/05_cohorts.sql` |
| Dashboard and its formulas | `dashboard/` |

## Run it

Needs Python 3.11+ and PostgreSQL. Create two databases, `retail` and `retail_test`.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Put your PostgreSQL password in `.env` and download the data, then:

```bash
python -m src.load_raw
python -m src.build_clean
python -m src.checks
python -m src.build_segments
python -m src.build_cohorts
```

## Tests

`python -m pytest` runs 32 tests on small samples where the right answer is known. They use `retail_test` only.

## Limitations

- £934,885 is past spending. It is not a forecast of what could be won back.
- Sales with no customer ID are left out of the customer analysis.
- Recency and frequency still count orders that were later cancelled. Only spend is net.
- Exact repeat lines on one invoice are treated as duplicates. Some could be genuine.
- The December 2009 group includes customers who were buying before the data starts, so it looks unusually loyal.
- December 2011 ends on the 9th, so it is left out of average retention.
- Segment cut-offs and the 90-day target are choices made for this project.

## What I would do next

Test the calls properly: contact a random half of a larger at-risk group, and compare how many return with the half not contacted.

---

Built by Mohamed Naveeth M, with AI assistance (Claude) for code and review.
