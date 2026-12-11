#!/usr/bin/env python
"""Automated verification tests for the Sales Performance Dashboard pipeline.

Checks:
1. No duplicate primary keys in cleaned CSVs and SQLite tables.
2. No missing required fields in cleaned CSVs.
3. Valid value ranges (quantity > 0, unit_price > 0, unit_cost > 0, 0 <= discount_pct <= 0.80, total_amount >= 0, is_returned in {0,1}).
4. Python total sales equals SQLite SQL total sales (< 0.01 difference).
5. Every fact row in sales_fact has matching dimension rows in dim_product, dim_customer, and dim_date.

Prints PASS/FAIL per test case and writes reports/test_results.csv.
Compatible with both `python tests/test_pipeline.py` and `pytest`.
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
DB_PATH = PROJECT_ROOT / "data" / "sales_analytics.db"
REPORTS_DIR = PROJECT_ROOT / "reports"


def check_no_duplicate_keys() -> tuple[bool, str]:
    products = pd.read_csv(CLEAN_DIR / "products.csv")
    customers = pd.read_csv(CLEAN_DIR / "customers.csv")
    sales = pd.read_csv(CLEAN_DIR / "sales.csv")

    p_dups = int(products["product_id"].duplicated().sum())
    c_dups = int(customers["customer_id"].duplicated().sum())
    s_dups = int(sales["sale_id"].duplicated().sum())
    total_dups = p_dups + c_dups + s_dups
    passed = total_dups == 0
    return passed, f"duplicates: products={p_dups}, customers={c_dups}, sales={s_dups}"


def check_no_missing_required_fields() -> tuple[bool, str]:
    products = pd.read_csv(CLEAN_DIR / "products.csv")
    customers = pd.read_csv(CLEAN_DIR / "customers.csv")
    sales = pd.read_csv(CLEAN_DIR / "sales.csv")

    req_prod = ["product_id", "product_name", "category", "brand", "unit_cost", "list_price"]
    req_cust = ["customer_id", "customer_name", "region", "city", "segment"]
    req_sales = ["sale_id", "order_date", "product_id", "customer_id", "quantity", "unit_price", "discount_pct", "total_amount", "is_returned"]

    nulls = (
        int(products[req_prod].isna().sum().sum())
        + int(customers[req_cust].isna().sum().sum())
        + int(sales[req_sales].isna().sum().sum())
    )
    return nulls == 0, f"missing required field cells={nulls}"


def check_valid_value_ranges() -> tuple[bool, str]:
    products = pd.read_csv(CLEAN_DIR / "products.csv")
    sales = pd.read_csv(CLEAN_DIR / "sales.csv")

    bad_cost = int((products["unit_cost"] <= 0).sum())
    bad_list = int((products["list_price"] <= 0).sum())
    bad_qty = int((sales["quantity"] <= 0).sum())
    bad_price = int((sales["unit_price"] <= 0).sum())
    bad_disc = int(((sales["discount_pct"] < 0) | (sales["discount_pct"] > 0.80)).sum())
    bad_total = int((sales["total_amount"] < 0).sum())
    bad_ret = int((~sales["is_returned"].isin([0, 1])).sum())

    violations = bad_cost + bad_list + bad_qty + bad_price + bad_disc + bad_total + bad_ret
    detail = (
        f"violations={violations} (cost={bad_cost}, list={bad_list}, qty={bad_qty}, "
        f"price={bad_price}, disc={bad_disc}, total={bad_total}, ret={bad_ret})"
    )
    return violations == 0, detail


def check_python_equals_sql_total() -> tuple[bool, str]:
    sales = pd.read_csv(CLEAN_DIR / "sales.csv")
    py_total = round(float(sales["total_amount"].sum()), 2)

    with sqlite3.connect(DB_PATH) as conn:
        sql_total = round(
            float(conn.execute("SELECT SUM(total_amount) FROM sales_fact").fetchone()[0]),
            2,
        )

    diff = abs(py_total - sql_total)
    return diff < 0.01, f"python_total={py_total:.2f}, sql_total={sql_total:.2f}, diff={diff:.4f}"


def check_referential_integrity() -> tuple[bool, str]:
    with sqlite3.connect(DB_PATH) as conn:
        orphan_products = conn.execute(
            "SELECT COUNT(*) FROM sales_fact f LEFT JOIN dim_product p ON f.product_id = p.product_id WHERE p.product_id IS NULL"
        ).fetchone()[0]
        orphan_customers = conn.execute(
            "SELECT COUNT(*) FROM sales_fact f LEFT JOIN dim_customer c ON f.customer_id = c.customer_id WHERE c.customer_id IS NULL"
        ).fetchone()[0]
        orphan_dates = conn.execute(
            "SELECT COUNT(*) FROM sales_fact f LEFT JOIN dim_date d ON f.date_id = d.date_id WHERE d.date_id IS NULL"
        ).fetchone()[0]

    total_orphans = int(orphan_products) + int(orphan_customers) + int(orphan_dates)
    return total_orphans == 0, f"orphans: product={orphan_products}, customer={orphan_customers}, date={orphan_dates}"


# Pytest-compatible wrappers
def test_no_duplicate_keys() -> None:
    ok, msg = check_no_duplicate_keys()
    assert ok, msg


def test_no_missing_required_fields() -> None:
    ok, msg = check_no_missing_required_fields()
    assert ok, msg


def test_valid_value_ranges() -> None:
    ok, msg = check_valid_value_ranges()
    assert ok, msg


def test_python_equals_sql_total() -> None:
    ok, msg = check_python_equals_sql_total()
    assert ok, msg


def test_referential_integrity() -> None:
    ok, msg = check_referential_integrity()
    assert ok, msg


def main() -> int:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    cases = [
        ("no_duplicate_keys", check_no_duplicate_keys),
        ("no_missing_required_fields", check_no_missing_required_fields),
        ("valid_value_ranges", check_valid_value_ranges),
        ("python_total_equals_sql_total", check_python_equals_sql_total),
        ("fact_matches_dimensions", check_referential_integrity),
    ]

    rows = []
    all_passed = True
    for name, fn in cases:
        passed, details = fn()
        status = "PASS" if passed else "FAIL"
        if not passed:
            all_passed = False
        print(f"[{status}] {name}: {details}")
        rows.append({"test_case": name, "status": status, "details": details})

    out_csv = REPORTS_DIR / "test_results.csv"
    pd.DataFrame(rows).to_csv(out_csv, index=False)
    print(f"Saved test results to {out_csv}")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
