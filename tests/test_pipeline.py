"""Runs the whole pipeline on a tiny workbook where we know the right answer for every row."""
import pandas as pd
import pytest

from src.db import connect, run_sql_file
from src.load_raw import COLUMNS, load, read_workbook
from src.checks import run_checks

UK = "United Kingdom"

SHEET_1 = [
    ("489434", "85048", "LIGHTS", 12, "2009-12-01 07:45", 6.95, 13085, UK),     # sale
    ("489434", "85048", "LIGHTS", 12, "2009-12-01 07:45", 6.95, 13085, UK),     # duplicate_line
    ("489435", "79323p", " PINK LIGHTS ", 2, "2009-12-01 07:46", 6.75, None, UK),  # sale, no customer
    ("C489449", "22087", "PAPER BUNTING", -12, "2009-12-01 10:33", 2.95, 16321, "Australia"),  # cancellation
    ("489440", "POST", "POSTAGE", 1, "2009-12-01 11:00", 18.00, 13085, UK),     # non_product
    ("489441", "21733", None, -5, "2009-12-01 12:00", 0.0, None, UK),           # invalid_amount
    ("A506401", "B", "Adjust bad debt", 1, "2010-04-29 13:36", -53594.36, None, UK),  # accounting_adjustment
    ("536365", "71053", "LANTERN", 6, "2010-12-01 08:26", 3.39, 17850, UK),     # sheet_overlap
]
SHEET_2 = [
    ("536365", "71053", "LANTERN", 6, "2010-12-01 08:26", 3.39, 17850, UK),     # sale
    ("536370", "22728", "ALARM CLOCK", 24, "2010-12-01 08:45", 3.75, 12583, "France"),  # sale
]


@pytest.fixture()
def pipeline(tmp_path):
    path = tmp_path / "sample.xlsx"
    with pd.ExcelWriter(path) as writer:
        for name, rows in (("Year 2009-2010", SHEET_1), ("Year 2010-2011", SHEET_2)):
            frame = pd.DataFrame(rows, columns=list(COLUMNS))
            frame["InvoiceDate"] = pd.to_datetime(frame["InvoiceDate"])
            # The real workbook stores most codes as numbers, so the sample does too.
            for column in ("Invoice", "StockCode"):
                frame[column] = [int(v) if v.isdigit() else v for v in frame[column]]
            frame.to_excel(writer, sheet_name=name, index=False)

    source = read_workbook(path)
    with connect("TEST_DATABASE_URL") as conn:
        load(conn, source)
        run_sql_file(conn, "02_clean.sql")
        yield conn, source


def test_each_row_gets_the_right_label(pipeline):
    conn, _ = pipeline
    labels = [r[0] for r in conn.execute("SELECT line_type FROM clean.transactions ORDER BY row_id")]
    assert labels == [
        "sale", "duplicate_line", "sale", "cancellation", "non_product",
        "invalid_amount", "accounting_adjustment", "sheet_overlap",
        "sale", "sale",
    ]


@pytest.mark.parametrize("code, label", [
    ("DCGS0058", "sale"), ("DCGSSGIRL", "sale"), ("SP1002", "sale"), ("PADS", "sale"), ("85123A", "sale"),
    ("POST", "non_product"), ("AMAZONFEE", "non_product"), ("gift_0001_20", "non_product"),
    ("TEST001", "non_product"), ("S", "non_product"),
])
def test_unusual_codes(pipeline, code, label):
    conn, _ = pipeline
    conn.execute("""INSERT INTO raw.transactions
        (source_sheet, invoice, stock_code, quantity, invoice_date, price)
        VALUES (2, '999999', %s, 1, '2011-01-05', 1)""", (code,))
    run_sql_file(conn, "02_clean.sql")
    found = conn.execute("SELECT line_type FROM clean.transactions WHERE invoice = '999999'").fetchone()[0]
    assert found == label


def test_sales_value_is_correct(pipeline):
    conn, _ = pipeline
    value = conn.execute("SELECT SUM(line_total) FROM clean.sales").fetchone()[0]
    assert float(value) == pytest.approx(12 * 6.95 + 2 * 6.75 + 6 * 3.39 + 24 * 3.75)


def test_customer_view_drops_unknown_customers(pipeline):
    conn, _ = pipeline
    assert conn.execute("SELECT COUNT(*) FROM clean.customer_sales").fetchone()[0] == 3


def test_text_is_standardised(pipeline):
    conn, _ = pipeline
    row = conn.execute("SELECT stock_code, description FROM clean.sales WHERE invoice = '489435'").fetchone()
    assert row == ("79323P", "PINK LIGHTS")


def test_checks_pass_on_good_data(pipeline):
    conn, source = pipeline
    assert {status for status, _, _ in run_checks(conn, source, len(source))} == {"PASS"}


def test_checks_catch_a_lost_row(pipeline):
    conn, source = pipeline
    conn.execute("DELETE FROM clean.transactions WHERE row_id = 1")
    failed = {name for status, name, _ in run_checks(conn, source) if status == "FAIL"}
    assert failed == {"Clean rows match raw", "Clean value matches raw"}
