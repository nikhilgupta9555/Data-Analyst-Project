#!/usr/bin/env python
"""Ingest and clean the retail sales CSV.

Usage:
    python ingest_clean.py <input_csv> <output_csv>

The script:
- Reads the CSV with pandas.
- Drops rows with all NaN values.
- Fills missing numeric fields with 0 and dates with a sentinel.
- Removes duplicate rows based on a primary key (order_id if present).
- Ensures proper date formatting (YYYY-MM-DD).
- Writes the cleaned data to a new CSV.
"""

import sys
import pandas as pd

def main(input_path: str, output_path: str):
    df = pd.read_csv(input_path)
    # Drop completely empty rows
    df.dropna(how="all", inplace=True)
    # Fill numeric NaNs with 0
    numeric_cols = df.select_dtypes(include="number").columns
    df[numeric_cols] = df[numeric_cols].fillna(0)
    # Fill date NaNs with a placeholder
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df["date"].fillna(pd.Timestamp("1970-01-01"), inplace=True)
        df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    # Remove duplicate rows based on a potential primary key
    pk_candidates = ["order_id", "sale_id", "transaction_id"]
    pk = next((c for c in pk_candidates if c in df.columns), None)
    if pk:
        df.drop_duplicates(subset=pk, inplace=True)
    df.to_csv(output_path, index=False)
    print(f"Cleaned data written to {output_path}")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python ingest_clean.py <input_csv> <output_csv>")
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])
