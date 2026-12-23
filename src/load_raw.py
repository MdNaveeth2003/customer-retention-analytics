"""Step 1: copy the Excel workbook into raw.transactions, unchanged."""
from pathlib import Path

import pandas as pd

from src.db import ROOT, connect, run_sql_file

WORKBOOK = ROOT / "data" / "raw" / "online_retail_II.xlsx"

COLUMNS = {
    "Invoice": "invoice",
    "StockCode": "stock_code",
    "Description": "description",
    "Quantity": "quantity",
    "InvoiceDate": "invoice_date",
    "Price": "price",
    "Customer ID": "customer_id",
    "Country": "country",
}


def read_workbook(path: Path) -> pd.DataFrame:
    """Read both yearly sheets into one table and remember which sheet each row came from."""
    if not path.exists():
        raise SystemExit(f"Workbook not found: {path}\nSee data/README.md for the download link.")

    # Codes are read as text: '85123A' is not a number, and 'C489449' means cancelled.
    text_columns = {"Invoice": str, "StockCode": str, "Description": str, "Country": str}
    sheets = pd.read_excel(path, sheet_name=None, dtype=text_columns, engine="calamine")
    if len(sheets) != 2:
        raise SystemExit(f"Expected 2 sheets, found {len(sheets)}: {list(sheets)}")

    frames = []
    for number, (name, frame) in enumerate(sheets.items(), start=1):
        missing = set(COLUMNS) - set(frame.columns)
        if missing:
            raise SystemExit(f"Sheet '{name}' is missing columns: {sorted(missing)}")
        frame = frame[list(COLUMNS)].rename(columns=COLUMNS)
        frame.insert(0, "source_sheet", number)
        frames.append(frame)

    data = pd.concat(frames, ignore_index=True)
    data["customer_id"] = data["customer_id"].astype("Int64")  # whole numbers that allow blanks
    return data


def load(conn, data: pd.DataFrame) -> None:
    """Rebuild the raw table and bulk-load it with COPY, much faster than row-by-row INSERT."""
    run_sql_file(conn, "01_raw_schema.sql")
    rows = data.astype(object).where(data.notna(), None)  # pandas blanks -> SQL NULL
    statement = f"COPY raw.transactions ({', '.join(data.columns)}) FROM STDIN"
    with conn.cursor() as cursor, cursor.copy(statement) as copy:
        for row in rows.itertuples(index=False, name=None):
            copy.write_row(row)


def main() -> None:
    print(f"Reading {WORKBOOK.name} (this can take a few minutes)...")
    data = read_workbook(WORKBOOK)
    print(f"Read {len(data):,} rows. Loading into PostgreSQL...")
    with connect() as conn:  # commits on success, rolls back on any error
        load(conn, data)
    print("Done: raw.transactions is ready.")


if __name__ == "__main__":
    main()
