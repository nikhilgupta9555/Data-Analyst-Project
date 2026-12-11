# Final Project Report: Sales Performance Dashboard

## Abstract
This project delivers an end-to-end retail analytics pipeline that transforms noisy, multi-table sales CSV exports into a validated star-schema warehouse, executive KPIs, visual reports, and interactive dashboard artifacts. Using a deterministic synthetic dataset (`seed=42`) covering `2,000` cleaned transactions across `35` products and `120` customers in 2025, the pipeline resolves `114` row-level data-quality defects across `15` audited rules without silent row drops. Analysis reveals **`$771,935.43`** in Gross Sales, **`$694,109.38`** in Net Sales, **`$292,120.57`** in Gross Profit (**37.84%** margin), and an **8.55%** overall return rate—concentrated sharply in the **`20%+` discount tier**, which exhibits a **25.25%** return rate (`$28,487.62` in returned revenue).

---

## 1. Problem
Retail sales reporting frequently suffers when product, customer, and transaction files contain duplicate primary keys, missing timestamps, non-positive quantities or prices, out-of-range discounts, and inconsistent text formatting. Without systematic cleaning, star-schema modeling, and cross-tool reconciliation, decision-makers lack trustworthy visibility into monthly growth, regional and category profitability, and revenue leakage from product returns.

---

## 2. Data and Cleaning
Raw data was generated into `data/raw/` (`products.csv`: `37` rows; `customers.csv`: `123` rows; `sales.csv`: `2,015` rows) and cleaned into `data/clean/` (`35`, `120`, and `2,000` rows respectively). All `15` transformation rules (`114` total row fixes) are recorded in `reports/data_quality_log.csv`:

| Issue | Rule Applied | Rows Affected |
|---|---|---:|
| `products.csv`: Duplicate `product_id` rows | Removed duplicate `product_id` rows keeping first occurrence | 2 |
| `products.csv`: Inconsistent text whitespace/casing (`category`, `brand`) | Trimmed whitespace and normalized canonical casing | 2 |
| `products.csv`: Negative or non-positive `unit_cost` | Converted negative `unit_cost` sign errors to positive values | 2 |
| `customers.csv`: Duplicate `customer_id` rows | Removed duplicate `customer_id` rows keeping first occurrence | 3 |
| `customers.csv`: Inconsistent text casing/whitespace (`region`, `segment`) | Stripped whitespace and standardized to Title Case | 3 |
| `customers.csv`: Missing `city` values | Imputed missing city using the modal city of the customer's region | 3 |
| `sales.csv`: Duplicate `sale_id` rows | Removed duplicate `sale_id` rows keeping first occurrence | 15 |
| `sales.csv`: Non-ISO `DD/MM/YYYY` `order_date` format | Parsed slash-delimited dates into ISO `YYYY-MM-DD` | 10 |
| `sales.csv`: Missing `order_date` values | Imputed via chronological forward-fill ordered by `sale_id` | 12 |
| `sales.csv`: Non-positive `quantity` (`<= 0`) | Converted negative values via `abs()` and replaced `0` with `1` | 8 |
| `sales.csv`: Non-positive or missing `unit_price` | Replaced with catalog `list_price` from cleaned `products.csv` | 6 |
| `sales.csv`: Missing `discount_pct` values | Filled missing entries with `0.0` | 10 |
| `sales.csv`: Out-of-range `discount_pct` (`< 0` or `> 0.80`) | Reset negatives to `0.0`; rescaled/capped high outliers within `[0, 0.50]` | 8 |
| `sales.csv`: Missing or mismatched `total_amount` | Recomputed as `round(quantity * unit_price * (1 - discount_pct), 2)` | 25 |
| `sales.csv`: Inconsistent whitespace/casing in `return_reason` | Trimmed whitespace and applied Title Case for returned orders | 5 |
| **Total Audited Fixes** | **15 rules (zero silent drops)** | **114** |

---

## 3. Design
The analytical warehouse (`sql/schema.sql`) uses a 4-table star schema in SQLite 3 (`data/sales_analytics.db`) with explicit `PRIMARY KEY`, `FOREIGN KEY`, and `CHECK` constraints, plus inline Oracle SQL migration notes:
- **`sales_fact`** (`2,000` rows; PK `sale_id`, FKs `product_id`, `customer_id`, `date_id`)
- **`dim_product`** (`35` rows; PK `product_id`, `category`, `subcategory`, `brand`, `unit_cost`, `list_price`)
- **`dim_customer`** (`120` rows; PK `customer_id`, `region`, `city`, `segment`)
- **`dim_date`** (`363` active calendar dates in 2025; PK `date_id`, `year`, `quarter`, `month`, `month_name`, `day`, `week_of_year`)

---

## 4. Implementation
1. **Data Generation & Dictionary (`src/01_generate_data.py`, `src/build_data_dictionary.py`):** Generated deterministic raw CSVs (`seed=42`) and `docs/Data_Dictionary.xlsx`.
2. **Cleaning Pipeline (`src/02_clean_data.py`):** Produced `data/clean/` CSVs and `reports/data_quality_log.csv`.
3. **SQL Warehouse & Queries (`src/03_load_sql.py`, `sql/queries.sql`):** Loaded `data/sales_analytics.db` and executed 7 SQL queries (using `JOIN`, `GROUP BY`, `CASE`, and `LAG() OVER (...)`) exporting CSVs to `reports/sql_results/`.
4. **KPIs, Charts & Notebook (`src/04_analysis_charts.py`, `notebooks/Analysis.ipynb`):** Saved `reports/kpis.json` and 4 PNG charts in `reports/charts/`, documented in a 14-cell Jupyter Notebook.
5. **Dashboards & BI Guides:** Built `app/streamlit_app.py`, `docs/PowerBI_Guide.md`, and `docs/Excel_Route_Guide.md`.

---

## 5. Results
### 5.1 Executive KPI Summary
| Metric | Value |
|---|---:|
| Total Cleaned Orders | 2,000 |
| Total Units Sold | 5,906 |
| Gross Sales | \$771,935.43 |
| Net Sales (Excluding Returns) | \$694,109.38 |
| Returned Sales | \$77,826.05 |
| Returned Orders | 171 |
| Overall Return Rate | 8.55% |
| Average Order Value (AOV) | \$385.97 |
| Total Product Cost | \$479,814.86 |
| Gross Profit | \$292,120.57 |
| Overall Profit Margin | 37.84% |

### 5.2 Category & Regional Breakdown
| Category | Orders | Gross Sales | Gross Profit | Margin % | Return Rate % |
|---|---:|---:|---:|---:|---:|
| Furniture | 444 | \$327,732.34 | \$126,809.20 | 38.69% | 10.59% |
| Electronics | 548 | \$316,515.93 | \$103,677.62 | 32.76% | 10.40% |
| Office Supplies | 527 | \$75,743.34 | \$34,359.85 | 45.36% | 6.45% |
| Accessories | 481 | \$51,943.82 | \$27,273.90 | 52.51% | 6.86% |

| Region | Orders | Gross Sales | Average Order Value | Return Rate % |
|---|---:|---:|---:|---:|
| North | 594 | \$242,351.13 | \$408.00 | 8.25% |
| West | 612 | \$213,984.30 | \$349.65 | 10.29% |
| South | 465 | \$182,392.73 | \$392.24 | 7.74% |
| East | 329 | \$133,207.27 | \$404.89 | 6.99% |

### 5.3 Problem Area: Discount Tiers vs. Return Rates
| Discount Tier | Orders | Returned Orders | Return Rate % | Gross Sales | Lost Revenue (Returns) |
|---|---:|---:|---:|---:|---:|
| High Discount (20%+) | 305 | 77 | 25.25% | \$106,709.03 | \$28,487.62 |
| Medium Discount (15%) | 236 | 16 | 6.78% | \$77,103.99 | \$5,601.50 |
| No Discount (0%) | 692 | 41 | 5.92% | \$291,444.82 | \$22,408.68 |
| Low Discount (1-10%) | 767 | 37 | 4.82% | \$296,677.59 | \$21,328.25 |

---

## 6. Insights and Recommendations
1. **Restrict `20%+` Discounting to Reduce Return Leakage:** Although the `20%+` discount tier generated `$106,709.03` across `305` orders, **25.25%** (`77` orders) were returned, eroding `$28,487.62` in revenue—more than five times the **4.82%** return rate of the `1-10%` tier. *Recommendation:* Cap standard promotional discounts at `15%` and classify `20%+` clearance items as final-sale.
2. **Focus Quality & Logistics Audits on Electronics, Furniture, and the West Region:** Electronics (`10.40%` return rate; `Defective` `$11,388.63` and `Late Delivery` `$10,635.11` leading return losses) and Furniture (`10.59%` return rate) account for the bulk of returned revenue, while **West** shows the highest regional return rate (**10.29%**, driven by `West / Corporate` at `11.91%`). *Recommendation:* Tighten packaging and carrier SLAs for West-region Corporate shipments.
3. **Leverage Q4 Seasonality and High-Margin Accessories:** Revenue peaked in **October 2025 (`$84,653.78`, +44.86% MoM)** and remained elevated in November (`$82,479.03`) and December (`$78,000.59`), whereas **February 2025 (`$40,110.44`)** was the weakest month. Meanwhile, **Accessories** delivers the highest profit margin (**52.51%**). *Recommendation:* Pre-stock top revenue drivers (`ProBook 14 Laptop` at `$126,064.71` and `Conference Table 6-Seat` at `$82,666.92`) before October and cross-sell Accessories bundles during February.

---

## 7. Testing
Automated verification (`tests/test_pipeline.py`) executed against `data/clean/` and `data/sales_analytics.db`, producing **5/5 PASS** results saved in `reports/test_results.csv`:
- `no_duplicate_keys`: **PASS** (`products=0, customers=0, sales=0`)
- `no_missing_required_fields`: **PASS** (`missing required field cells=0`)
- `valid_value_ranges`: **PASS** (`violations=0`)
- `python_total_equals_sql_total`: **PASS** (`python_total=771935.43, sql_total=771935.43, diff=0.0000`)
- `fact_matches_dimensions`: **PASS** (`orphans: product=0, customer=0, date=0`)

---

## 8. Limitations
- The dataset is synthetic (`seed=42`) rather than live ERP/POS transaction data; seasonal weights and return probabilities reflect modeled assumptions.
- `app/streamlit_app.py` was syntax-verified (`py_compile`), and Power BI/Excel deliverables are provided as implementation guides because `streamlit` and desktop Power BI/Excel UIs were not executed in this environment.
- Oracle SQL syntax differences are documented inline in `sql/schema.sql` and `sql/queries.sql` rather than executed against a live Oracle instance.

---

## 9. Conclusion
The Sales Performance Dashboard project fulfills all functional, data-quality, modeling, reconciliation, and reporting requirements. Every metric in this report is reproducible from raw generation through automated SQL and Python tests, providing clear operational levers to protect margins and curb return losses.

---

## 10. References
- Pipeline implementation: `src/01_generate_data.py`, `src/02_clean_data.py`, `src/03_load_sql.py`, `src/04_analysis_charts.py`
- SQL & Schema artifacts: `sql/schema.sql`, `sql/queries.sql`, `docs/schema_diagram.md`
- Reports & Verification: `reports/data_quality_log.csv`, `reports/kpis.json`, `reports/test_results.csv`, `reports/sql_results/*.csv`
- Guides & Apps: `notebooks/Analysis.ipynb`, `app/streamlit_app.py`, `docs/PowerBI_Guide.md`, `docs/Excel_Route_Guide.md`
