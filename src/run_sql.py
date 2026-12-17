"""Load the clean data into DuckDB and run every query in sql/queries.sql.

Creates data/processed/airline.duckdb (open it with the DuckDB CLI, DBeaver,
or `duckdb.connect()` in a notebook) and prints each KPI table.

Usage:
    python src/run_sql.py              # run all queries
    python src/run_sql.py worst_routes # run one query by name
"""
import re
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PARQUET = ROOT / "data" / "processed" / "flights_clean.parquet"
DB_PATH = ROOT / "data" / "processed" / "airline.duckdb"
SQL_FILE = ROOT / "sql" / "queries.sql"


def load_queries(path: Path = SQL_FILE) -> dict[str, str]:
    """Split queries.sql into {name: sql} using the '-- name:' markers."""
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"^-- name:\s*(\w+)\s*$", text, flags=re.MULTILINE)
    return {name: sql.strip() for name, sql in zip(parts[1::2], parts[2::2])}


def connect() -> duckdb.DuckDBPyConnection:
    if not PARQUET.exists():
        sys.exit("Clean data not found. Run `python src/clean.py` first.")
    con = duckdb.connect(str(DB_PATH))
    con.execute(f"CREATE OR REPLACE TABLE flights AS SELECT * FROM read_parquet('{PARQUET.as_posix()}')")
    return con


def main():
    con = connect()
    n = con.execute("SELECT COUNT(*) FROM flights").fetchone()[0]
    print(f"Loaded {n:,} rows into {DB_PATH.relative_to(ROOT)}\n")

    queries = load_queries()
    wanted = sys.argv[1:] or list(queries)
    pd.set_option("display.width", 160)
    pd.set_option("display.max_columns", 20)
    for name in wanted:
        if name not in queries:
            print(f"Unknown query '{name}'. Available: {', '.join(queries)}")
            continue
        print(f"=== {name} ===")
        print(con.execute(queries[name]).df().to_string(index=False))
        print()
    con.close()


if __name__ == "__main__":
    main()
