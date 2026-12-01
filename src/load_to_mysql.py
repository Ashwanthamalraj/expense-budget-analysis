"""Create the MySQL database/tables and load the CSV files.
Usage:  python src/load_to_mysql.py
Credentials via env vars: MYSQL_USER, MYSQL_PASSWORD, MYSQL_HOST, MYSQL_PORT
"""
import os
from pathlib import Path
from urllib.parse import quote_plus
import pandas as pd
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
user = os.getenv("MYSQL_USER", "root")
pw = quote_plus(os.getenv("MYSQL_PASSWORD", ""))   # handles @ # etc. in passwords
host = os.getenv("MYSQL_HOST", "localhost")
port = os.getenv("MYSQL_PORT", "3306")

server = create_engine(f"mysql+pymysql://{user}:{pw}@{host}:{port}/")
with server.begin() as conn:
    for stmt in (ROOT / "sql" / "schema.sql").read_text().split(";"):
        if stmt.strip():
            conn.execute(text(stmt))

db = create_engine(f"mysql+pymysql://{user}:{pw}@{host}:{port}/expense_tracker")
for table, date_cols in [("categories", []), ("income", ["income_date"]),
                         ("budgets", ["budget_month"]), ("expenses", ["expense_date"])]:
    df = pd.read_csv(ROOT / "data" / f"{table}.csv", parse_dates=date_cols)
    df.to_sql(table, db, if_exists="append", index=False)
    print(f"Loaded {len(df):>4} rows into {table}")
