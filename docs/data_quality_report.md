# Data Quality Report

## Overview
This report documents the data quality checks performed on the **Retail Sales** datasets (`products.csv`, `customers.csv`, `sales.csv`) by `src/02_clean_data.py` and verified by `tests/test_pipeline.py`.

## Cleaning Summary (`reports/data_quality_log.csv`)
- **Raw -> Clean Row Counts:**
  - `products.csv`: `37` -> `35` rows (`2` duplicate `product_id` rows removed)
  - `customers.csv`: `123` -> `120` rows (`3` duplicate `customer_id` rows removed)
  - `sales.csv`: `2,015` -> `2,000` rows (`15` duplicate `sale_id` rows removed)
- **Total Rules Executed:** `15` rules | **Total Row Fixes Logged:** `114` | **Silent Drops:** `0`

## Verification Checks Performed (`reports/test_results.csv`)
| Check | Description | Expected Result | Actual Result |
|---|---|---|---|
| Duplicate Keys | Primary key uniqueness (`product_id`, `customer_id`, `sale_id`) | `0` duplicates | **PASS** (`products=0, customers=0, sales=0`) |
| Missing Required Fields | Null count across required columns in cleaned CSVs | `0` missing cells | **PASS** (`missing required field cells=0`) |
| Value Ranges | `unit_cost > 0`, `list_price > 0`, `quantity > 0`, `unit_price > 0`, `0 <= discount_pct <= 0.80`, `total_amount >= 0`, `is_returned IN {0,1}` | `0` violations | **PASS** (`violations=0`) |
| Python vs. SQL Reconciliation | Cleaned CSV `SUM(total_amount)` vs. SQLite `sales_fact` | Difference `< 0.01` | **PASS** (`771935.43` vs `771935.43`, `diff=0.0000`) |
| Referential Integrity | All `sales_fact` foreign keys exist in `dim_product`, `dim_customer`, `dim_date` | `0` orphan rows | **PASS** (`product=0, customer=0, date=0`) |
