"""Step 5: measure how many customers come back in the months after their first purchase."""
import sys

from src.db import connect, run_sql_file


def everyone_is_counted_once(conn) -> bool:
    """Each customer belongs to one cohort and is active in that cohort's first month."""
    cohort_total, active_total = conn.execute("""
        SELECT SUM(cohort_customers), SUM(active_customers)
        FROM analytics.cohort_retention WHERE month_number = 0
    """).fetchone()
    customers = conn.execute(
        "SELECT COUNT(DISTINCT customer_id) FROM clean.customer_sales").fetchone()[0]
    return cohort_total == active_total == customers


def main() -> None:
    with connect() as conn:
        run_sql_file(conn, "05_cohorts.sql")
        if not everyone_is_counted_once(conn):
            conn.rollback()
            sys.exit("[FAIL] Cohort totals do not match the number of customers.")
        curve = conn.execute("""
            SELECT month_number, cohorts, retention_pct FROM analytics.retention_curve
            WHERE month_number IN (1, 2, 3, 6, 9, 12, 18) ORDER BY month_number
        """).fetchall()
        cohorts = conn.execute("""
            SELECT cohort_month, cohort_customers,
                   MAX(retention_pct) FILTER (WHERE month_number = 1  AND is_complete_month),
                   MAX(retention_pct) FILTER (WHERE month_number = 3  AND is_complete_month),
                   MAX(retention_pct) FILTER (WHERE month_number = 12 AND is_complete_month)
            FROM analytics.cohort_retention
            GROUP BY cohort_month, cohort_customers ORDER BY cohort_month
        """).fetchall()

    print("[PASS] Every customer is in exactly one cohort\n")
    print(f"{'months later':>12}{'cohorts':>9}{'% who bought':>14}")
    for month, count, pct in curve:
        print(f"{month:>12}{count:>9}{pct:>14}")

    print(f"\n{'first bought':<14}{'customers':>10}{'month 1 %':>11}{'month 3 %':>11}{'month 12 %':>12}")
    for month, size, *rates in cohorts:
        one, three, twelve = ("-" if rate is None else str(rate) for rate in rates)
        print(f"{month:%Y-%m}{size:>17,}{one:>11}{three:>11}{twelve:>12}")


if __name__ == "__main__":
    main()
