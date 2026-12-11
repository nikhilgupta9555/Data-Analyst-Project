# Viva Preparation & Code Walkthrough (P18)

This guide explains every script in the **Sales Performance Dashboard** pipeline in plain English and prepares you for your project viva with 10 likely questions and model answers.

---

## Part 1: Line-by-Line / Block-by-Block Code Explanation

### 1. `src/01_generate_data.py` — Synthetic Raw Data Generator
- `SEED = 42` & `rng = np.random.default_rng(SEED)`: Locks the random number generator so every run creates the exact same numbers (`$771,935.43` gross sales, `2,000` unique orders).
- `build_products(rng)`: Builds a 35-item catalog (`product_id` 101–135) across 4 categories (`Electronics`, `Furniture`, `Office Supplies`, `Accessories`), then injects 2 messy text rows (`" electronics "`, `"ecocraft"`), 2 negative `unit_cost` values, and 2 duplicate rows (`37` raw rows total).
- `build_customers(rng)`: Creates 120 customers (`customer_id` 1001–1120) across 4 regions (`North`, `South`, `East`, `West`) and 3 segments (`Consumer`, `Corporate`, `Home Office`), then injects 3 missing `city` values, 3 casing/whitespace errors, and 3 duplicates (`123` raw rows total).
- `build_sales(products, customers, rng)`: Generates 2,000 orders across Jan–Dec 2025 with higher return probability when `discount_pct >= 0.20` or category is `Furniture`/`Electronics`. Then injects 12 missing dates, 10 `DD/MM/YYYY` slash dates, 10 missing discounts, 8 non-positive quantities, 6 non-positive prices, 8 out-of-range discounts, 12 missing/mismatched `total_amount` values, 5 messy `return_reason` strings, and 15 duplicate rows (`2,015` raw rows total).

### 2. `src/02_clean_data.py` — Data Cleaning & Audit Logger
- `add_log(log_rows, issue, rule_applied, rows_affected)`: Appends one structured record per cleaning rule so **zero rows are silently dropped or altered**.
- `clean_products()`:
  1. Deduplicates `product_id` keeping the first occurrence (`2` rows removed).
  2. Strips whitespace and standardizes `category` and `brand` casing (`2` rows fixed).
  3. Converts negative `unit_cost` values with `.abs()` (`2` rows fixed).
- `clean_customers()`:
  1. Deduplicates `customer_id` (`3` rows removed).
  2. Strips whitespace and applies Title Case to `region` and `segment` (`3` rows fixed).
  3. Imputes missing `city` values using the most common (`mode`) city in that customer's region (`3` rows fixed).
- `clean_sales()`:
  1. Deduplicates `sale_id` (`15` rows removed).
  2. Parses mixed `DD/MM/YYYY` strings into ISO `YYYY-MM-DD` (`10` rows fixed).
  3. Sorts by `sale_id` and forward-fills (`ffill`) missing `order_date` values (`12` rows fixed).
  4. Fixes `quantity <= 0` using `abs()` for negatives and `1` for zeros (`8` rows fixed).
  5. Replaces `unit_price <= 0` from the cleaned `products` catalog `list_price` (`6` rows fixed).
  6. Fills missing `discount_pct` with `0.0` (`10` rows fixed) and fixes out-of-range discounts (`< 0` -> `0.0`, `> 0.80` -> rescaled/capped within `[0, 0.50]`, `8` rows fixed).
  7. Recomputes `total_amount = round(quantity * unit_price * (1 - discount_pct), 2)` wherever missing or mismatched (`25` rows fixed).
  8. Standardizes `return_reason` casing/whitespace (`5` rows fixed).
- Outputs `data/clean/*.csv` and `reports/data_quality_log.csv` (`15` rules, `114` total row fixes).

### 3. `sql/schema.sql` & `src/03_load_sql.py` — Star Schema & SQL Query Runner
- `sql/schema.sql`: Enables `PRAGMA foreign_keys = ON;`, drops old tables cleanly, and creates 3 dimension tables (`dim_product`, `dim_customer`, `dim_date`) plus 1 fact table (`sales_fact`) with `PRIMARY KEY`, `FOREIGN KEY`, `NOT NULL`, and `CHECK` constraints, plus 3 indexes.
- `build_dim_date()`: Extracts every unique `order_date` (`363` dates) and computes `year`, `quarter`, `month`, `month_name`, `day`, and `week_of_year`.
- `parse_named_queries()`: Splits `sql/queries.sql` by `-- QUERY: <name>` markers, runs each of the 7 queries via `pd.read_sql_query()`, and saves each result CSV into `reports/sql_results/`.

### 4. `sql/queries.sql` — 7 Analytical Queries
- `q1_overall_kpis`: Uses `COUNT`, `SUM`, `AVG`, and `CASE WHEN is_returned = ...` to compute Gross Sales (`$771,935.43`), Net Sales (`$694,109.38`), AOV (`$385.97`), and Return Rate (`8.55%`).
- `q2_monthly_mom_growth`: Joins `sales_fact` with `dim_date` and uses the `LAG(monthly_revenue) OVER (ORDER BY year, month)` window function to calculate Month-over-Month revenue change and percentage growth.
- `q3_region_segment_performance` & `q4_category_profitability`: Join `dim_customer` / `dim_product`, group by region/segment and category, and compute profit margin `%`.
- `q5_top10_products`: Ranks the top 10 SKUs by revenue (`ProBook 14 Laptop` leads at `$126,064.71`).
- `q6_discount_tier_returns` & `q7_return_reasons_breakdown`: Use `CASE` bucketing and `COALESCE(NULLIF(...))` to isolate the `20%+` discount return problem (`25.25%` return rate).

### 5. `src/04_analysis_charts.py` & `tests/test_pipeline.py`
- `04_analysis_charts.py`: Merges cleaned tables, computes all KPIs into `reports/kpis.json`, and saves 4 titled Matplotlib PNG charts into `reports/charts/`.
- `test_pipeline.py`: Runs 5 automated assertions (`no_duplicate_keys`, `no_missing_required_fields`, `valid_value_ranges`, `python_total_equals_sql_total`, `fact_matches_dimensions`) and writes `reports/test_results.csv` (`5/5 PASS`).

---

## Part 2: 10 Practice Viva Questions & Model Answers

1. **Q: Why did you design a Star Schema instead of keeping everything in one flat CSV table?**
   - **A:** A star schema separates descriptive attributes (`dim_product`, `dim_customer`, `dim_date`) from transactional measurements (`sales_fact`). This avoids repeating product/customer details across 2,000+ rows, enforces referential integrity via foreign keys, simplifies Power BI/SQL joins, and improves query performance via indexed dimension keys.

2. **Q: What does "Do not silently drop rows" mean in your cleaning script, and how did you implement it?**
   - **A:** It means never deleting or altering defective records without an audit trail. Every duplicate removal and value repair in `src/02_clean_data.py` is counted and written to `reports/data_quality_log.csv` with `issue`, `rule_applied`, and `rows_affected` (`15` rules totaling `114` fixes).

3. **Q: Why did you impute missing `order_date` values using forward-fill (`ffill`) instead of `1970-01-01`?**
   - **A:** Using a `1970-01-01` sentinel creates a fake outlier bucket in 1970 that distorts monthly time-series charts and `LAG()` MoM calculations. Forward-filling after sorting by `sale_id` preserves realistic chronological continuity within 2025, and the 12 affected rows are still logged in `data_quality_log.csv`.

4. **Q: Explain the difference between Gross Sales and Net Sales in your KPIs.**
   - **A:** Gross Sales (`$771,935.43`) sums `total_amount` across all `2,000` valid orders, whereas Net Sales (`$694,109.38`) sums only non-returned orders (`is_returned = 0`). The difference (`$77,826.05`) represents revenue lost to the `171` returned orders (`8.55%` return rate).

5. **Q: How did you verify that your Python calculations and SQL queries agree?**
   - **A:** In `tests/test_pipeline.py`, `check_python_equals_sql_total()` compares `SUM(total_amount)` from cleaned `sales.csv` in pandas against `SELECT SUM(total_amount) FROM sales_fact` in SQLite. Both equal `771935.43` with `diff = 0.0000`.

6. **Q: How does the `LAG()` window function work in `q2_monthly_mom_growth`?**
   - **A:** `LAG(monthly_revenue) OVER (ORDER BY year, month)` retrieves the previous month's revenue on the same row without needing a self-join. That lets us compute `mom_diff` and `mom_growth_pct` directly (for example, October 2025 grew `+44.86%` over September 2025).

7. **Q: What SQL syntax changes are required when migrating `sql/schema.sql` and `sql/queries.sql` from SQLite to Oracle?**
   - **A:** In DDL, SQLite `INTEGER`, `TEXT`, and `REAL` map to Oracle `NUMBER`, `VARCHAR2`/`DATE`, and `NUMBER(10,2)`. In queries, SQLite's `SUBSTR(date_id, 1, 7)` becomes `TO_CHAR(date_id, 'YYYY-MM')`, `LIMIT 10` becomes `FETCH FIRST 10 ROWS ONLY`, and `COALESCE(NULLIF(col, ''), 'Unspecified')` simplifies to `NVL(col, 'Unspecified')` because Oracle treats empty strings as `NULL`.

8. **Q: What is the biggest operational problem uncovered by your analysis?**
   - **A:** Deep discounting (`20%+` tier) strongly correlates with returns: across `305` high-discount orders, `77` were returned (**25.25%** return rate), losing `$28,487.62`, compared to only **4.82%** returns in the `1-10%` discount tier.

9. **Q: Which category brings the most revenue vs. the highest profit margin?**
   - **A:** **Furniture** leads total revenue (`$327,732.34`, `38.69%` margin) slightly ahead of **Electronics** (`$316,515.93`, `32.76%` margin), while **Accessories** achieves the highest profit margin at **52.51%** (`$27,273.90` profit on `$51,943.82` sales).

10. **Q: What `CHECK` constraints protect data quality at the database layer?**
    - **A:** `sql/schema.sql` enforces `unit_cost > 0`, `list_price > 0`, `quantity > 0`, `unit_price > 0`, `0 <= discount_pct <= 0.80`, `total_amount >= 0`, `is_returned IN (0, 1)`, and enumerated domain checks on `category`, `region`, and `segment`. Even if someone bypasses `02_clean_data.py`, SQLite rejects invalid inserts.
