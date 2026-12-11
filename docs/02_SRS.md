# Software Requirements Specification (SRS): Sales Performance Dashboard

## 1. Introduction
### 1.1 Purpose
This Software Requirements Specification (SRS) defines the functional, non-functional, data, and acceptance requirements for the **Sales Performance Dashboard** analytics pipeline. It serves as the technical blueprint for data ingestion, cleaning, star-schema storage, SQL querying, visualization, and automated verification.

### 1.2 Business Questions Answered
1. What are overall Gross Sales, Net Sales (excluding returns), Total Orders, Average Order Value (AOV), and Return Rate?
2. How do monthly revenue and Month-over-Month (MoM) growth trend across the 12-month period?
3. Which geographic regions and customer segments contribute the highest sales and AOV?
4. Which product categories and top-10 products drive the highest revenue and profit margins?
5. Which operational problem areas (discount tiers and categories) drive elevated product return rates?

---

## 2. Overall Description
### 2.1 User Classes
- **Data Analyst / Student Developer:** Runs Python pipeline scripts, executes SQL queries, inspects quality logs, and maintains the Jupyter Notebook.
- **Business / Sales Manager:** Reviews executive KPIs, monthly trends, regional breakdowns, and return/discount problem areas via charts, Streamlit, Power BI, or Excel.
- **Academic Evaluator / Reviewer:** Inspects documentation, data dictionary, SQL schema, test results, and reproducibility.

### 2.2 Assumptions
- Raw input data arrives as structured CSV files (`products.csv`, `customers.csv`, `sales.csv`) in `data/raw/`.
- Analytical SQL runs locally on SQLite 3 (`data/sales_analytics.db`), while Oracle SQL compatibility differences are explicitly documented for enterprise deployment.
- Every cleaning transformation is deterministic and reversible via re-running the pipeline from raw files.

### 2.3 Constraints
- All Python processing must rely on standard scientific packages (`pandas`, `numpy`, `matplotlib`, `openpyxl`, `sqlite3`) with fixed random seeds (`42`).
- No rows may be silently dropped during cleaning; every repair or deduplication action must be recorded in `reports/data_quality_log.csv`.
- Final reports and `README.md` must cite only verified numbers produced by the pipeline.

---

## 3. Functional Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| FR1 | The system shall generate deterministic synthetic CSV files (`products.csv`, `customers.csv`, `sales.csv`) into `data/raw/` using a fixed seed (`42`) with documented data-quality defects. | High |
| FR2 | The cleaning script (`src/02_clean_data.py`) shall standardize text casing/whitespace, normalize date formats to `YYYY-MM-DD`, repair invalid numeric values, deduplicate primary keys, and recalculate `total_amount`. | High |
| FR3 | The cleaning script shall write cleaned CSVs to `data/clean/` and record every fix in `reports/data_quality_log.csv` (`issue`, `rule_applied`, `rows_affected`) without silently dropping rows. | High |
| FR4 | The system shall define a 4-table star schema (`dim_product`, `dim_customer`, `dim_date`, `sales_fact`) in `sql/schema.sql` with primary keys, foreign keys, and `CHECK` constraints. | High |
| FR5 | The SQL loader (`src/03_load_sql.py`) shall initialize `data/sales_analytics.db`, load cleaned CSVs, execute all 7 queries in `sql/queries.sql`, and export each query output as CSV to `reports/sql_results/`. | High |
| FR6 | The analysis script (`src/04_analysis_charts.py`) shall compute KPIs into `reports/kpis.json` and export 4 titled PNG charts (monthly trend, region, category, problem area) to `reports/charts/`. | High |
| FR7 | The system shall provide an explanatory Jupyter Notebook (`notebooks/Analysis.ipynb`) with markdown explanations before every code cell and data-backed recommendations. | Medium |
| FR8 | The system shall provide an interactive Streamlit dashboard (`app/streamlit_app.py`) with sidebar filters, 4 KPI tiles, 3 interactive/filtered charts, and a data-source caption. | Medium |
| FR9 | The system shall provide step-by-step Power BI (`docs/PowerBI_Guide.md`) and Excel (`docs/Excel_Route_Guide.md`) instructions covering modeling, DAX/formulas, and dashboard layout. | Medium |
| FR10 | The test suite (`tests/test_pipeline.py`) shall verify key uniqueness, non-null required fields, valid value ranges, referential integrity, and Python-vs-SQL total parity, saving `reports/test_results.csv`. | High |

---

## 4. Non-Functional Requirements
| ID | Category | Requirement | How Measured |
|----|----------|-------------|--------------|
| NFR1 | Reproducibility | Pipeline execution from raw generation to KPI export must produce identical outputs across runs. | Re-running `01` through `04` yields byte/value-identical `reports/kpis.json` (fixed seed `42`). |
| NFR2 | Data Accuracy | Python-computed total sales must match SQL `SUM(total_amount)` exactly. | Automated test assertion in `tests/test_pipeline.py`: `abs(py_total - sql_total) < 0.01`. |
| NFR3 | Auditability | 100% of row modifications or deduplications during cleaning must be logged. | Every non-zero cleaning rule writes an entry to `reports/data_quality_log.csv`. |
| NFR4 | Performance | End-to-end pipeline execution (`01`–`04` + tests) must complete quickly on a standard laptop. | Wall-clock runtime under 15 seconds for ~2,000+ sales transactions. |
| NFR5 | Portability | SQLite database and standard Python scripts must run offline without external database servers. | Verified execution using built-in `sqlite3` and local CSVs. |
| NFR6 | Maintainability | Scripts must follow modular separation (`src/`, `sql/`, `docs/`, `reports/`, `tests/`, `app/`). | All modules run independently via CLI and pass `tests/test_pipeline.py`. |

---

## 5. Data Requirements
- **Primary Keys:** `product_id`, `customer_id`, `date_id`, and `sale_id` must be unique and non-null in `data/clean/` and `data/sales_analytics.db`.
- **Referential Integrity:** Every `product_id`, `customer_id`, and `date_id` in `sales_fact` must exist in its corresponding dimension table.
- **Valid Ranges:** `quantity > 0`, `unit_price > 0`, `unit_cost > 0`, `0 <= discount_pct <= 0.80`, `total_amount >= 0`, and `is_returned IN (0, 1)`.
- **Date Standards:** All dates stored in ISO-8601 `YYYY-MM-DD` format spanning calendar year 2025.

---

## 6. Acceptance Criteria
1. All 4 pipeline scripts (`src/01_generate_data.py` through `src/04_analysis_charts.py`) execute with exit code `0`.
2. `reports/data_quality_log.csv` accounts for every duplicate, missing value, invalid number, and inconsistent text fix.
3. All 7 SQL queries in `sql/queries.sql` execute without error and export CSVs to `reports/sql_results/`.
4. `reports/kpis.json` and 4 PNG charts exist and reflect the cleaned dataset totals.
5. `tests/test_pipeline.py` outputs `PASS` for every test case and writes `reports/test_results.csv`.
