"""Step 3: prove that no row or pound went missing between Excel and the clean layer."""
import sys

import pandas as pd

from src.db import connect
from src.load_raw import WORKBOOK, read_workbook

PUBLISHED_ROWS = 1_067_371  # row count stated on the UCI dataset page


def run_checks(conn, source: pd.DataFrame, published_rows: int | None = None) -> list[tuple]:
    """Return (status, check, detail) for each check."""
    results = []

    def check(name, passed, detail, warn_only=False):
        status = "PASS" if passed else ("WARN" if warn_only else "FAIL")
        results.append((status, name, detail))

    def one(sql):
        return conn.execute(sql).fetchone()

    excel_rows = len(source)
    excel_value = float((source["quantity"] * source["price"]).sum())
    raw_rows, raw_value = one("SELECT COUNT(*), SUM(quantity * price) FROM raw.transactions")
    clean_rows, clean_value = one("SELECT COUNT(*), SUM(line_total) FROM clean.transactions")

    if published_rows is not None:
        check("Excel rows match the UCI page", excel_rows == published_rows,
              f"{excel_rows:,} vs {published_rows:,}")
    check("Raw rows match Excel", raw_rows == excel_rows, f"{raw_rows:,} vs {excel_rows:,}")
    check("Raw value matches Excel", abs(float(raw_value) - excel_value) < 0.01,
          f"{raw_value:,.2f} vs {excel_value:,.2f}")
    check("Clean rows match raw", clean_rows == raw_rows, f"{clean_rows:,} vs {raw_rows:,}")
    check("Clean value matches raw", clean_value == raw_value,
          f"{clean_value:,.2f} vs {raw_value:,.2f}")

    bad_sales = one("SELECT COUNT(*) FROM clean.sales WHERE quantity <= 0 OR price <= 0")[0]
    check("Every sale has a positive amount", bad_sales == 0, f"{bad_sales:,} bad rows")

    # We drop the overlap from sheet 1, so each of those rows must also be in sheet 2.
    unmatched = one("""
        WITH start AS (
            SELECT MIN(invoice_date) AS t FROM raw.transactions WHERE source_sheet = 2
        )
        SELECT COUNT(*) FROM (
            SELECT invoice, stock_code, quantity, invoice_date, price, customer_id
            FROM raw.transactions, start WHERE source_sheet = 1 AND invoice_date >= t
            EXCEPT ALL
            SELECT invoice, stock_code, quantity, invoice_date, price, customer_id
            FROM raw.transactions WHERE source_sheet = 2
        ) AS missing
    """)[0]
    check("Overlap rows also exist in sheet 2", unmatched == 0,
          f"{unmatched:,} unmatched rows", warn_only=True)
    return results


def main() -> None:
    print("Re-reading the workbook to compare it with the database...")
    source = read_workbook(WORKBOOK)
    with connect() as conn:
        results = run_checks(conn, source, PUBLISHED_ROWS)
        summary = conn.execute("""
            SELECT line_type, COUNT(*), SUM(line_total)
            FROM clean.transactions GROUP BY line_type ORDER BY COUNT(*) DESC
        """).fetchall()

    print()
    for status, name, detail in results:
        print(f"[{status}] {name}: {detail}")
    print(f"\n{'line_type':<24}{'rows':>12}{'value (GBP)':>18}")
    for line_type, rows, value in summary:
        print(f"{line_type:<24}{rows:>12,}{value:>18,.2f}")

    if any(status == "FAIL" for status, _, _ in results):
        sys.exit("\nAt least one check failed. Do not continue until it is fixed.")


if __name__ == "__main__":
    main()
