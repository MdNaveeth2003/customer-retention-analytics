"""Checks cohort retention on a few customers whose answers we can count by hand."""
from datetime import date

import pytest

from src.build_cohorts import everyone_is_counted_once
from src.db import connect, run_sql_file

# customer: purchase dates. The data ends on 9 April, so April is incomplete.
PURCHASES = {
    1: ["2011-01-05", "2011-01-20", "2011-02-10"],  # twice in January still counts once
    2: ["2011-01-07", "2011-03-15"],
    3: ["2011-01-09"],
    4: ["2011-01-31", "2011-02-01", "2011-04-09"],
    5: ["2011-03-02"],
}


@pytest.fixture()
def conn():
    with connect("TEST_DATABASE_URL") as connection:
        run_sql_file(connection, "01_raw_schema.sql")
        number = 500000
        for customer, days in PURCHASES.items():
            for day in days:
                number += 1
                connection.execute("""INSERT INTO raw.transactions
                    (source_sheet, invoice, stock_code, quantity, invoice_date, price, customer_id)
                    VALUES (2, %s, '12345', 1, %s, 10, %s)""", (str(number), date.fromisoformat(day), customer))
        run_sql_file(connection, "02_clean.sql")
        run_sql_file(connection, "05_cohorts.sql")
        yield connection


def test_january_cohort(conn):
    rows = conn.execute("""SELECT month_number, active_customers, retention_pct, is_complete_month
        FROM analytics.cohort_retention WHERE cohort_month = '2011-01-01' ORDER BY month_number""").fetchall()
    assert [(m, a, float(p), done) for m, a, p, done in rows] == [
        (0, 4, 100.0, True), (1, 2, 50.0, True), (2, 1, 25.0, True), (3, 1, 25.0, False),
    ]


def test_month_with_no_buyers_shows_zero(conn):
    row = conn.execute("""SELECT active_customers FROM analytics.cohort_retention
        WHERE cohort_month = '2011-03-01' AND month_number = 1""").fetchone()
    assert row == (0,)


def test_average_ignores_the_incomplete_month(conn):
    curve = dict(conn.execute("SELECT month_number, retention_pct FROM analytics.retention_curve"))
    assert {k: float(v) for k, v in curve.items()} == {0: 100.0, 1: 50.0, 2: 25.0}


def test_everyone_is_counted_once(conn):
    assert everyone_is_counted_once(conn)
