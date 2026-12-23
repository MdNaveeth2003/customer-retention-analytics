"""Database connection and SQL file helpers."""
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def connect(variable: str = "DATABASE_URL") -> psycopg.Connection:
    url = os.getenv(variable)
    if not url:
        raise SystemExit(f"{variable} is not set. Copy .env.example to .env and fill it in.")
    return psycopg.connect(url)


def run_sql_file(conn: psycopg.Connection, name: str) -> None:
    conn.execute((ROOT / "sql" / name).read_text(encoding="utf-8"))
