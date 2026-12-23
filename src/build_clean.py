"""Step 2: build the clean layer from the raw layer."""
from src.db import connect, run_sql_file


def main() -> None:
    with connect() as conn:
        run_sql_file(conn, "02_clean.sql")
    print("Done: clean.transactions, clean.sales and clean.customer_sales are ready.")


if __name__ == "__main__":
    main()
