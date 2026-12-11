# Project Synopsis: Sales Performance Dashboard

## 1. Problem Statement
Mid-sized retail businesses often store sales, product, and customer records across disconnected CSV exports that contain duplicates, missing dates, invalid numeric entries, and inconsistent text labels. Without a reliable cleaning pipeline and structured relational data model, managers cannot accurately track revenue, regional performance, or product return patterns. This project builds an end-to-end retail analytics pipeline that cleans raw sales data, loads it into a star-schema database, and surfaces key performance indicators (KPIs) through automated charts and interactive dashboards.

## 2. Measurable Objectives
1. **Data Quality & Cleaning:** Build a reproducible Python cleaning pipeline that detects and logs 100% of injected data-quality anomalies (duplicates, missing values, invalid numbers, inconsistent text) into `reports/data_quality_log.csv` without silently dropping rows.
2. **Relational Warehouse & SQL Analytics:** Load 100% of cleaned records into a 4-table SQLite star schema (`dim_product`, `dim_customer`, `dim_date`, `sales_fact`) and answer all core business questions using 7 validated SQL queries.
3. **KPI & Reconciliation Accuracy:** Compute core financial KPIs (Gross Sales, Net Sales, Average Order Value, Return Rate, and MoM Growth) in both Python and SQL with 0.00% discrepancy (`< 0.1%` tolerance) verified by automated tests.
4. **Actionable Visualisation:** Deliver 4 publication-ready PNG charts, an explanatory Jupyter Notebook, a Streamlit interactive dashboard (`app/streamlit_app.py`), and complete Power BI / Excel implementation guides.

## 3. Scope (In / Out)
### In Scope
- Deterministic synthetic retail dataset generation (`products.csv`, `customers.csv`, `sales.csv`) with controlled data-quality defects.
- Automated pandas cleaning pipeline with full audit logging (`data_quality_log.csv`).
- SQLite star schema DDL (`sql/schema.sql`) with Oracle migration notes and 7 analytical SQL queries (`sql/queries.sql`).
- Automated KPI calculation (`reports/kpis.json`), 4 PNG charts, Jupyter Notebook (`notebooks/Analysis.ipynb`), Streamlit app, Power BI / Excel guides, and automated pipeline tests.

### Out of Scope
- Real-time streaming ingestion (Kafka/Spark) or live ERP/CRM API connectors.
- Predictive machine learning forecasting or customer churn modeling.
- Production cloud hosting or enterprise authentication/RBAC setup.

## 4. Data Source
A deterministic synthetic retail dataset (`seed=42`) representing 12 months (Jan–Dec 2025) of multi-region B2C/B2B sales across 4 product categories (`Electronics`, `Furniture`, `Office Supplies`, `Accessories`), 4 regions (`North`, `South`, `East`, `West`), and 3 customer segments (`Consumer`, `Corporate`, `Home Office`).

## 5. Tools & Technologies
- **Language & Libraries:** Python 3.14, `pandas`, `numpy`, `matplotlib`, `openpyxl`
- **Database & SQL:** SQLite 3 (local execution) with documented Oracle SQL equivalents
- **BI & Reporting:** Streamlit, Power BI Desktop (DAX & Star Schema guide), Excel Power Query / Pivot Tables guide, Jupyter Notebook, Markdown

## 6. Deliverables
- `docs/01_Synopsis.md`, `docs/02_SRS.md`, `docs/Data_Dictionary.xlsx`, `docs/schema_diagram.md`, `docs/03_Report.md`
- `src/01_generate_data.py`, `src/02_clean_data.py`, `src/03_load_sql.py`, `src/04_analysis_charts.py`
- `sql/schema.sql`, `sql/queries.sql`
- `reports/data_quality_log.csv`, `reports/kpis.json`, 4 PNG charts, `reports/test_results.csv`
- `notebooks/Analysis.ipynb`, `app/streamlit_app.py`, `tests/test_pipeline.py`, `README.md`

## 7. 6-Week Work Plan
| Week | Phase | Key Activities | Milestone / Output |
|------|-------|----------------|--------------------|
| Week 1 | Project Definition & Planning | Finalise problem statement, objectives, business questions, synopsis, and SRS | `docs/01_Synopsis.md`, `docs/02_SRS.md` |
| Week 2 | Data Generation & Dictionary | Generate synthetic raw CSVs with known defects; create Excel data dictionary | `src/01_generate_data.py`, `docs/Data_Dictionary.xlsx` |
| Week 3 | Data Cleaning & Quality Audit | Implement pandas cleaning rules and audit log; validate row counts | `src/02_clean_data.py`, `reports/data_quality_log.csv` |
| Week 4 | Data Modeling & SQL | Build SQLite star schema, loader script, ER diagram, and 7 SQL KPI queries | `sql/schema.sql`, `src/03_load_sql.py`, `sql/queries.sql` |
| Week 5 | Analysis, Charts & Dashboards | Compute KPIs, export 4 PNGs, build Notebook, Streamlit app, and BI guides | `src/04_analysis_charts.py`, `notebooks/Analysis.ipynb`, `app/streamlit_app.py` |
| Week 6 | Testing, README & Final Report | Run automated verification suite, finalise README and final project report | `tests/test_pipeline.py`, `README.md`, `docs/03_Report.md` |

## 8. Expected Outcome
A fully reproducible, tested, and documented retail analytics solution that transforms noisy raw CSV files into verified executive KPIs and pinpoints revenue leakage caused by excessive discounting and product returns.
