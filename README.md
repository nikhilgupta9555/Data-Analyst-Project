# Sales Performance Dashboard

## Problem
Mid-sized retail operations often track products, customers, and sales transactions in disconnected CSV exports containing duplicate keys, missing dates, invalid numeric values, and inconsistent text casing. Without automated cleaning and a star-schema warehouse, KPIs such as revenue, regional performance, and return rates become unreliable. This project implements a complete, reproducible analytics pipeline from synthetic raw data generation through SQLite warehousing, Python KPI analysis, automated testing, and interactive dashboards.

## Key Results (Verified Pipeline Numbers)
- **Total Orders & Units:** `2,000` cleaned orders (`5,906` units sold) across `35` products and `120` customers (Jan–Dec 2025).
- **Gross Sales:** `$771,935.43` (matched identically between Python and SQLite: `diff = 0.0000`).
- **Net Sales (Excluding Returns):** `$694,109.38` (`$77,826.05` lost across `171` returned orders; **8.55%** overall return rate).
- **Average Order Value (AOV):** `$385.97` | **Gross Profit:** `$292,120.57` (**37.84%** profit margin).
- **Peak & Lowest Month:** Peak in **October 2025 (`$84,653.78`, +44.86% MoM)**; lowest in **February 2025 (`$40,110.44`)**.
- **Top Region & Category:** **North** (`$242,351.13`, AOV `$408.00`); **Furniture** (`$327,732.34`, `38.69%` margin) followed closely by **Electronics** (`$316,515.93`, `32.76%` margin).
- **Primary Problem Area:** Orders with **20%+ discounts** (`305` orders) suffered a **25.25%** return rate (`77` returns, **`$28,487.62`** lost revenue), over 5x higher than the **4.82%** return rate on `1-10%` discounts.
- **Data Cleaning & Tests:** `15` logged cleaning rules fixed `114` row-level issues (`0` silent drops); **5/5 automated test cases passed** (`reports/test_results.csv`).

## Folder Structure
```text
data_analyst_project/
├── frontend/
│   ├── index.html                    # Standalone Vanilla JS dashboard structure (Vercel-ready)
│   ├── styles.css                    # Responsive dashboard stylesheet
│   ├── app.js                        # Interactive charts, filters, CSV cleaner & What-If simulator
│   └── data/                         # Bundled warehouse CSVs for static hosting (Vercel)
├── data/
│   ├── raw/                          # Raw synthetic CSVs with injected defects
│   ├── clean/                        # Audited cleaned CSVs (products, customers, sales)
│   └── sales_analytics.db            # SQLite 3 star-schema warehouse
├── docs/
│   ├── 01_Synopsis.md                # One-page project synopsis & 6-week plan
│   ├── 02_SRS.md                     # Software Requirements Specification (FR1-FR10, NFR1-NFR6)
│   ├── 03_Report.md                  # Final project report with verified results
│   ├── Data_Dictionary.xlsx          # Excel data dictionary + sample rows
│   ├── Excel_Route_Guide.md          # Power Query & Pivot Table implementation guide
│   ├── PowerBI_Guide.md              # Power BI star schema, DAX & 3-page layout guide
│   ├── data_quality_report.md        # Data quality audit summary
│   └── schema_diagram.md             # Mermaid ER diagram & draw.io guide
├── notebooks/
│   └── Analysis.ipynb                # Step-by-step Jupyter notebook with insights
├── reports/
│   ├── charts/                       # 4 PNG charts (trend, region, category, problem area)
│   ├── sql_results/                  # CSV outputs from all 7 SQL queries
│   ├── data_quality_log.csv          # Row-level cleaning audit log (15 rules, 114 fixes)
│   ├── kpis.json                     # Machine-readable KPI summary & breakdowns
│   └── test_results.csv              # Automated test suite PASS/FAIL results
├── scripts/                          # Legacy Oracle/CSV helper scripts
├── sql/
│   ├── schema.sql                    # SQLite star schema DDL (+ Oracle notes)
│   ├── queries.sql                   # 7 analytical SQL queries (JOIN, GROUP BY, CASE, LAG)
│   └── kpi_queries.sql               # Legacy Oracle KPI views
├── src/
│   ├── 01_generate_data.py           # Deterministic raw dataset generator (seed=42)
│   ├── 02_clean_data.py              # Pandas cleaner + data_quality_log.csv
│   ├── 03_load_sql.py                # SQLite loader & query exporter
│   ├── 04_analysis_charts.py         # KPI computation (kpis.json) & 4 PNG charts
│   ├── build_data_dictionary.py      # Generates docs/Data_Dictionary.xlsx
│   └── build_notebook.py             # Generates notebooks/Analysis.ipynb
├── tests/
│   └── test_pipeline.py              # 5 automated pipeline & reconciliation tests
└── README.md
```

## How to Run in 5 Steps
1. **Generate raw datasets (`data/raw/`):**
   ```bash
   python src/01_generate_data.py
   ```
2. **Clean data & generate audit log (`data/clean/` & `reports/data_quality_log.csv`):**
   ```bash
   python src/02_clean_data.py
   ```
3. **Build SQLite warehouse & export 7 SQL query CSVs (`data/sales_analytics.db` & `reports/sql_results/`):**
   ```bash
   python src/03_load_sql.py
   ```
4. **Compute KPIs & generate 4 PNG charts (`reports/kpis.json` & `reports/charts/`):**
   ```bash
   python src/04_analysis_charts.py
   ```
5. **Run verification tests & launch the Vanilla JS dashboard:**
   ```bash
   python tests/test_pipeline.py
   python -m http.server 8080 --directory frontend
   ```
   For Vercel deployment, set **Root Directory** to `frontend` (no build command or output override required).

## Data Source
Deterministic synthetic retail dataset generated by `src/01_generate_data.py` with `SEED = 42`, modeling calendar year 2025 across `35` products (`4` categories), `120` customers (`4` regions, `3` segments), and `2,000` unique orders (`2,015` raw rows before deduplication).

## Assumptions
- Gross Sales equals `SUM(total_amount)` across all valid cleaned transactions (`quantity * unit_price * (1 - discount_pct)`).
- Net Sales excludes returned orders (`is_returned == 0`).
- Gross Profit equals `total_amount - (quantity * unit_cost)`.
- Missing `order_date` entries (`12` rows) are imputed chronologically via forward-fill ordered by `sale_id` rather than using a `1970-01-01` sentinel that would distort monthly trend charts.

## AI Usage
An AI coding assistant was used to structure documentation (`01_Synopsis.md`, `02_SRS.md`, `03_Report.md`), scaffold Python/SQL/Streamlit pipeline code following the project Prompt Pack (`P1`–`P17`), and generate verification tests. All pipeline scripts and numerical outputs were executed locally and reconciled via `tests/test_pipeline.py`.

## Demo Link
- Static Vanilla JS app: `frontend/` (deployable directly on Vercel with Root Directory set to `frontend`, or locally via `python -m http.server 8080 --directory frontend`; Power BI and Excel step-by-step guides are available in [docs/PowerBI_Guide.md](docs/PowerBI_Guide.md) and [docs/Excel_Route_Guide.md](docs/Excel_Route_Guide.md)).
