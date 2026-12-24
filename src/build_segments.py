"""Step 4: score each customer, assign a segment and check the totals."""
import sys

from src.db import connect, run_sql_file


def totals_match(conn) -> bool:
    """Every customer appears once, and their spend adds up to the clean layer."""
    customers, spend = conn.execute(
        "SELECT COUNT(*), SUM(net_spend) FROM analytics.customer_segments").fetchone()
    expected_customers = conn.execute(
        "SELECT COUNT(DISTINCT customer_id) FROM clean.customer_sales").fetchone()[0]
    expected_spend = conn.execute("""
        SELECT SUM(line_total) FROM clean.transactions
        WHERE line_type IN ('sale', 'cancellation')
          AND customer_id IN (SELECT customer_id FROM clean.customer_sales)
    """).fetchone()[0]
    return customers == expected_customers and spend == expected_spend


def main() -> None:
    with connect() as conn:
        run_sql_file(conn, "04_segments.sql")
        if not totals_match(conn):
            conn.rollback()
            sys.exit("[FAIL] Segment totals do not match the clean layer.")
        rows = conn.execute("""
            SELECT segment, customers, net_spend, pct_of_spend, last_year_spend, avg_days_since_purchase
            FROM analytics.segment_summary ORDER BY net_spend DESC
        """).fetchall()

    print("[PASS] Customers and spend match the clean layer\n")
    print(f"{'segment':<24}{'customers':>10}{'net spend':>16}{'% spend':>9}{'last year':>16}{'avg days':>10}")
    for segment, customers, net, share, last_year, days in rows:
        print(f"{segment:<24}{customers:>10,}{net:>16,.2f}{share:>9}{last_year:>16,.2f}{days:>10}")


if __name__ == "__main__":
    main()
