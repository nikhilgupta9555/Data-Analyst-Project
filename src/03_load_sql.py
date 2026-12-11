#!/usr/bin/env python
"""Initialize SQLite warehouse from sql/schema.sql, load cleaned CSVs, and run sql/queries.sql."""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
DB_PATH = PROJECT_ROOT / "data" / "sales_analytics.db"
SCHEMA_PATH = PROJECT_ROOT / "sql" / "schema.sql"
QUERIES_PATH = PROJECT_ROOT / "sql" / "queries.sql"
SQL_RESULTS_DIR = PROJECT_ROOT / "reports" / "sql_results"


def build_dim_date(sales_df: pd.DataFrame) -> pd.DataFrame:
    """Create dim_date rows for all unique dates present in cleaned sales."""
    unique_dates = pd.to_datetime(sales_df["order_date"].unique()).sort_values()
    dim_date = pd.DataFrame(
        {
            "date_id": unique_dates.strftime("%Y-%m-%d"),
            "year": unique_dates.year.astype(int),
            "quarter": unique_dates.quarter.astype(int),
            "month": unique_dates.month.astype(int),
            "month_name": unique_dates.strftime("%B"),
            "day": unique_dates.day.astype(int),
            "week_of_year": unique_dates.isocalendar().week.astype(int).values,
        }
    )
    return dim_date


def parse_named_queries(sql_text: str) -> list[tuple[str, str]]:
    """Split sql/queries.sql into (query_name, sql_statement) pairs."""
    pattern = re.compile(r"^--\s*QUERY:\s*([A-Za-z0-9_]+)\s*$", re.MULTILINE)
    matches = list(pattern.finditer(sql_text))
    queries: list[tuple[str, str]] = []
    for idx, match in enumerate(matches):
        name = match.group(1)
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(sql_text)
        block = sql_text[start:end].strip()
        # Strip trailing comment lines after the terminating semicolon
        semi_pos = block.rfind(";")
        if semi_pos != -1:
            block = block[: semi_pos + 1]
        queries.append((name, block.strip()))
    return queries


def main() -> None:
    SQL_RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    products_df = pd.read_csv(CLEAN_DIR / "products.csv")
    customers_df = pd.read_csv(CLEAN_DIR / "customers.csv")
    sales_df = pd.read_csv(CLEAN_DIR / "sales.csv", keep_default_na=False)
    dim_date_df = build_dim_date(sales_df)

    fact_df = sales_df.rename(columns={"order_date": "date_id"})[
        [
            "sale_id",
            "product_id",
            "customer_id",
            "date_id",
            "quantity",
            "unit_price",
            "discount_pct",
            "total_amount",
            "is_returned",
            "return_reason",
        ]
    ]

    if DB_PATH.exists():
        DB_PATH.unlink()

    with sqlite3.connect(DB_PATH) as conn:
        schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
        conn.executescript(schema_sql)

        products_df.to_sql("dim_product", conn, if_exists="append", index=False)
        customers_df.to_sql("dim_customer", conn, if_exists="append", index=False)
        dim_date_df.to_sql("dim_date", conn, if_exists="append", index=False)
        fact_df.to_sql("sales_fact", conn, if_exists="append", index=False)
        conn.commit()

        print(f"SQLite warehouse built at {DB_PATH}:")
        print(f"  dim_product : {len(products_df)} rows")
        print(f"  dim_customer: {len(customers_df)} rows")
        print(f"  dim_date    : {len(dim_date_df)} rows")
        print(f"  sales_fact  : {len(fact_df)} rows")

        queries_text = QUERIES_PATH.read_text(encoding="utf-8")
        named_queries = parse_named_queries(queries_text)
        print(f"\nExecuting {len(named_queries)} queries from {QUERIES_PATH.name}:")
        for q_name, q_sql in named_queries:
            res_df = pd.read_sql_query(q_sql, conn)
            out_csv = SQL_RESULTS_DIR / f"{q_name}.csv"
            res_df.to_csv(out_csv, index=False)
            print(f"  {q_name} -> {out_csv.relative_to(PROJECT_ROOT)} ({len(res_df)} rows)")


if __name__ == "__main__":
    main()
