"""Checks the segment rules on ten customers whose answers we can work out by hand."""
from datetime import date, timedelta

import pytest

from src.build_segments import totals_match
from src.db import connect, run_sql_file

LAST_SALE = date(2011, 12, 9)

# customer: (days before the last sale of each order, value of each order)
ORDERS = {
    1: ([0, 30, 60, 90, 400], 500),   # Champion
    2: ([345, 360, 375, 390], 500),   # High value, at risk
    3: ([5], 50),                     # New
    4: ([350], 40),                   # Lower value, inactive
    5: ([10, 200], 45),               # Regular
    6: ([0], 9000),                   # everything cancelled: No net spend
    7: ([310], 45),
    8: ([320], 30),
    9: ([200, 210], 60),
    10: ([150, 160], 70),
}


@pytest.fixture()
def conn():
    with connect("TEST_DATABASE_URL") as connection:
        run_sql_file(connection, "01_raw_schema.sql")
        insert = """INSERT INTO raw.transactions
            (source_sheet, invoice, stock_code, quantity, invoice_date, price, customer_id)
            VALUES (2, %s, '12345', %s, %s, %s, %s)"""
        number = 500000
        for customer, (days, value) in ORDERS.items():
            for day in days:
                number += 1
                connection.execute(insert, (str(number), 1, LAST_SALE - timedelta(day), value, customer))
        connection.execute(insert, ("C599999", -1, LAST_SALE, 9000, 6))
        run_sql_file(connection, "02_clean.sql")
        run_sql_file(connection, "04_segments.sql")
        yield connection


def get(conn, customer, column):
    return conn.execute(
        f"SELECT {column} FROM analytics.customer_segments WHERE customer_id = %s", (customer,)
    ).fetchone()[0]


@pytest.mark.parametrize("customer, segment", [
    (1, "Champion"), (2, "High value, at risk"), (3, "New"),
    (4, "Lower value, inactive"), (5, "Regular"), (6, "No net spend"),
])
def test_segments(conn, customer, segment):
    assert get(conn, customer, "segment") == segment


def test_cancelled_order_is_subtracted(conn):
    assert get(conn, 6, "gross_spend") == 9000
    assert get(conn, 6, "net_spend") == 0


def test_last_year_spend_ignores_older_orders(conn):
    assert get(conn, 1, "net_spend") == 2500
    assert get(conn, 1, "last_year_spend") == 2000  # the order 400 days back is left out


def test_recency_counts_from_the_day_after_the_last_sale(conn):
    assert get(conn, 1, "recency_days") == 1


def test_equal_customers_get_equal_scores(conn):
    scores = conn.execute(
        "SELECT DISTINCT f_score FROM analytics.customer_segments WHERE frequency = 1 AND net_spend > 0")
    assert len(scores.fetchall()) == 1


def test_totals_match_clean_layer(conn):
    assert totals_match(conn)


def test_win_back_list_holds_only_at_risk_customers(conn):
    assert [r[0] for r in conn.execute("SELECT customer_id FROM analytics.win_back_list")] == [2]
