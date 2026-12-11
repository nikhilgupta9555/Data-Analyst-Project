#!/usr/bin/env python
"""Load cleaned sales data into Oracle.

Usage:
    python load_to_oracle.py <cleaned_csv>

The script expects the Oracle connection string in the environment variable
ORACLE_CONN (e.g. "oracle+cx_oracle://user:pass@host:1521/xe"). It:
1. Reads the cleaned CSV with pandas.
2. Inserts rows into dimension tables (creates missing entries).
3. Inserts facts into `sales_fact`.
"""

import os
import sys
import pandas as pd
from sqlalchemy import create_engine, text

def get_engine():
    conn_str = os.getenv("ORACLE_CONN")
    if not conn_str:
        raise RuntimeError("Please set ORACLE_CONN environment variable with the Oracle SQLAlchemy URL.")
    return create_engine(conn_str)

def upsert_dim(df, table, key_col, engine):
    # Insert distinct dimension rows, ignoring duplicates
    distinct = df[[key_col] + [c for c in df.columns if c != key_col]].drop_duplicates()
    distinct.to_sql(table, con=engine, if_exists='append', index=False, method='multi')

def main(csv_path: str):
    df = pd.read_csv(csv_path)
    # Assume columns: sale_id, product_id, product_name, category, subcategory, brand,
    # date (YYYY-MM-DD), customer_id, customer_name, region, city, segment,
    # quantity, unit_price, total_amount
    engine = get_engine()
    # Load dimensions
    prod_cols = ["product_id", "product_name", "category", "subcategory", "brand"]
    upsert_dim(df[prod_cols], "dim_product", "product_id", engine)
    date_df = pd.DataFrame({
        "date_id": pd.to_datetime(df["date"]).dt.date,
    })
    date_df["year"] = date_df["date_id"].apply(lambda d: d.year)
    date_df["month"] = date_df["date_id"].apply(lambda d: d.month)
    date_df["day"] = date_df["date_id"].apply(lambda d: d.day)
    date_df["quarter"] = date_df["date_id"].apply(lambda d: (d.month - 1) // 3 + 1)
    date_df["week_of_year"] = date_df["date_id"].apply(lambda d: d.isocalendar()[1])
    upsert_dim(date_df, "dim_date", "date_id", engine)
    cust_cols = ["customer_id", "customer_name", "region", "city", "segment"]
    upsert_dim(df[cust_cols], "dim_customer", "customer_id", engine)

    # Load fact table
    fact_cols = ["sale_id", "product_id", "date_id", "customer_id", "quantity", "unit_price", "total_amount"]
    df["date_id"] = pd.to_datetime(df["date"]).dt.date
    df[fact_cols].to_sql("sales_fact", con=engine, if_exists='append', index=False, method='multi')
    print("Data loaded into Oracle successfully.")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python load_to_oracle.py <cleaned_csv>")
        sys.exit(1)
    main(sys.argv[1])
