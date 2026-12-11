#!/usr/bin/env python
"""Generate notebooks/Analysis.ipynb with markdown explanations before every code cell."""

from __future__ import annotations

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"


def md_cell(source: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in source.splitlines()[:-1]] + ([source.splitlines()[-1]] if source.splitlines() else []),
    }


def code_cell(source: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in source.splitlines()[:-1]] + ([source.splitlines()[-1]] if source.splitlines() else []),
    }


def main() -> None:
    NOTEBOOKS_DIR.mkdir(parents=True, exist_ok=True)

    cells = [
        md_cell(
            "# Sales Performance Dashboard — Exploratory & KPI Analysis\n\n"
            "This notebook walks through the cleaned retail dataset (`data/clean/`), verifies data quality audit results, "
            "computes executive KPIs, visualizes the four core performance views, and summarizes data-backed recommendations."
        ),
        md_cell(
            "### Step 1: Import Libraries and Load Cleaned Data\n"
            "**What:** Import `pandas`, `matplotlib`, and `pathlib`, then load `sales.csv`, `products.csv`, and `customers.csv` from `data/clean/`.\n"
            "**Why:** Starting from the audited `data/clean/` tables ensures all duplicates, missing values, and formatting inconsistencies have already been resolved."
        ),
        code_cell(
            "import json\n"
            "import sqlite3\n"
            "from pathlib import Path\n"
            "import pandas as pd\n"
            "import matplotlib.pyplot as plt\n\n"
            "ROOT = Path('..') if Path('../data/clean').exists() else Path('.')\n"
            "sales = pd.read_csv(ROOT / 'data/clean/sales.csv', keep_default_na=False)\n"
            "products = pd.read_csv(ROOT / 'data/clean/products.csv')\n"
            "customers = pd.read_csv(ROOT / 'data/clean/customers.csv')\n"
            "quality_log = pd.read_csv(ROOT / 'reports/data_quality_log.csv')\n\n"
            "df = sales.merge(products, on='product_id', how='left').merge(customers, on='customer_id', how='left')\n"
            "df['order_dt'] = pd.to_datetime(df['order_date'])\n"
            "df['year_month'] = df['order_dt'].dt.to_period('M').astype(str)\n"
            "df['gross_profit'] = df['total_amount'] - (df['quantity'] * df['unit_cost'])\n"
            "print(f'Loaded {len(df)} cleaned sales rows across {df[\"product_id\"].nunique()} products and {df[\"customer_id\"].nunique()} customers.')"
        ),
        md_cell(
            "### Step 2: Review the Data Quality Cleaning Log\n"
            "**What:** Display `reports/data_quality_log.csv` summarizing every cleaning rule and row count.\n"
            "**Why:** Confirming that all 15 rules executed transparently without silent row drops builds confidence before computing financial KPIs."
        ),
        code_cell(
            "print(f'Total cleaning fixes applied: {quality_log[\"rows_affected\"].sum()}')\n"
            "quality_log"
        ),
        md_cell(
            "### Step 3: Compute Executive KPIs and Cross-Check Against SQLite\n"
            "**What:** Compute Gross Sales, Net Sales, Returned Sales, Average Order Value (AOV), Return Rate, and Gross Profit in pandas, then compare Gross Sales with SQLite `sales_fact`.\n"
            "**Why:** Reconciling Python totals against the relational warehouse guarantees zero calculation drift across tools."
        ),
        code_cell(
            "gross_sales = round(df['total_amount'].sum(), 2)\n"
            "net_sales = round(df.loc[df['is_returned'] == 0, 'total_amount'].sum(), 2)\n"
            "returned_sales = round(df.loc[df['is_returned'] == 1, 'total_amount'].sum(), 2)\n"
            "aov = round(df['total_amount'].mean(), 2)\n"
            "return_rate = round(100.0 * df['is_returned'].mean(), 2)\n"
            "gross_profit = round(df['gross_profit'].sum(), 2)\n"
            "margin_pct = round(100.0 * gross_profit / gross_sales, 2)\n\n"
            "with sqlite3.connect(ROOT / 'data/sales_analytics.db') as conn:\n"
            "    sql_total = pd.read_sql_query('SELECT ROUND(SUM(total_amount), 2) AS total FROM sales_fact', conn).iloc[0, 0]\n\n"
            "print(f'Gross Sales   : ${gross_sales:,.2f} (SQLite: ${sql_total:,.2f})')\n"
            "print(f'Net Sales     : ${net_sales:,.2f}')\n"
            "print(f'Returned Sales: ${returned_sales:,.2f} ({return_rate:.2f}% return rate)')\n"
            "print(f'AOV           : ${aov:,.2f}')\n"
            "print(f'Gross Profit  : ${gross_profit:,.2f} ({margin_pct:.2f}% margin)')"
        ),
        md_cell(
            "### Step 4: Analyze Monthly Revenue Trend & MoM Growth\n"
            "**What:** Aggregate Gross Sales and Net Sales by month and plot the 2025 trajectory.\n"
            "**Why:** Identifying seasonal peaks (e.g., Q4) and slow months informs inventory and promotional timing."
        ),
        code_cell(
            "monthly = df.groupby('year_month', as_index=False).agg(\n"
            "    orders=('sale_id', 'count'),\n"
            "    gross_sales=('total_amount', 'sum'),\n"
            "    net_sales=('total_amount', lambda s: s[df.loc[s.index, 'is_returned'] == 0].sum())\n"
            ").sort_values('year_month')\n"
            "monthly['mom_pct'] = (monthly['gross_sales'].pct_change() * 100).round(2)\n\n"
            "fig, ax = plt.subplots(figsize=(10, 4))\n"
            "ax.plot(monthly['year_month'], monthly['gross_sales'], marker='o', label='Gross Sales')\n"
            "ax.plot(monthly['year_month'], monthly['net_sales'], marker='s', linestyle='--', label='Net Sales')\n"
            "ax.set_title('Monthly Gross vs Net Sales (2025)')\n"
            "ax.set_xlabel('Month')\n"
            "ax.set_ylabel('Sales ($)')\n"
            "ax.tick_params(axis='x', rotation=45)\n"
            "ax.legend()\n"
            "plt.tight_layout()\n"
            "plt.show()\n"
            "monthly"
        ),
        md_cell(
            "### Step 5: Evaluate Regional and Category Performance\n"
            "**What:** Group sales by region and product category to compare revenue volume, AOV, profit margin, and return rates.\n"
            "**Why:** Separating top-line revenue leaders from high-margin categories helps allocate regional marketing budgets."
        ),
        code_cell(
            "by_region = df.groupby('region', as_index=False).agg(\n"
            "    orders=('sale_id', 'count'),\n"
            "    gross_sales=('total_amount', 'sum'),\n"
            "    aov=('total_amount', 'mean'),\n"
            "    return_rate_pct=('is_returned', lambda s: round(100 * s.mean(), 2))\n"
            ").sort_values('gross_sales', ascending=False)\n\n"
            "by_category = df.groupby('category', as_index=False).agg(\n"
            "    orders=('sale_id', 'count'),\n"
            "    gross_sales=('total_amount', 'sum'),\n"
            "    gross_profit=('gross_profit', 'sum'),\n"
            "    return_rate_pct=('is_returned', lambda s: round(100 * s.mean(), 2))\n"
            ").sort_values('gross_sales', ascending=False)\n"
            "by_category['margin_pct'] = (100 * by_category['gross_profit'] / by_category['gross_sales']).round(2)\n\n"
            "display(by_region)\n"
            "display(by_category)"
        ),
        md_cell(
            "### Step 6: Diagnose the Problem Area — Discount Tiers vs. Product Returns\n"
            "**What:** Bucket transactions into four discount tiers (`0%`, `1-10%`, `15%`, `20%+`) and compare return rates and lost revenue.\n"
            "**Why:** Pinpointing whether aggressive discounting drives disproportionate returns exposes preventable margin leakage."
        ),
        code_cell(
            "df['discount_tier'] = df['discount_pct'].apply(\n"
            "    lambda d: 'No Discount (0%)' if d == 0 else ('Low (1-10%)' if d <= 0.10 else ('Medium (15%)' if d <= 0.15 else 'High (20%+)'))\n"
            ")\n"
            "by_tier = df.groupby('discount_tier', as_index=False).agg(\n"
            "    orders=('sale_id', 'count'),\n"
            "    returned_orders=('is_returned', 'sum'),\n"
            "    return_rate_pct=('is_returned', lambda s: round(100 * s.mean(), 2)),\n"
            "    gross_sales=('total_amount', 'sum'),\n"
            "    lost_revenue=('total_amount', lambda s: round(s[df.loc[s.index, 'is_returned'] == 1].sum(), 2))\n"
            ").sort_values('return_rate_pct', ascending=False)\n"
            "by_tier"
        ),
        md_cell(
            "## Insights & Data-Backed Recommendations\n\n"
            "1. **Cap Deep Discounting (`20%+` Tier):** While orders with `20%+` discounts generated `$106,709.03` in gross sales across `305` orders, **25.25%** (`77` orders) were returned, causing **`$28,487.62`** in lost revenue — compared to only **4.82%** returns on `1-10%` discounts (`$21,328.25` lost across `767` orders). *Recommendation:* Cap promotional discounts at `15%` or make `20%+` clearance offers final-sale.\n"
            "2. **Capitalize on Q4 Momentum:** Sales peaked in **October 2025 (`$84,653.78`, +44.86% MoM)** and remained strong through November (`$82,479.03`) and December (`$78,000.59`), whereas **February 2025 (`$40,110.44`)** was the lowest month. *Recommendation:* Pre-stock top sellers (`ProBook 14 Laptop` at `$126,064.71` and `Conference Table 6-Seat` at `$82,666.92`) before October and run targeted `5-10%` bundles in February.\n"
            "3. **Investigate West Region Returns & Protect High-Margin Categories:** **North** led revenue (`$242,351.13`, AOV `$408.00`), while **West** recorded the highest regional return rate (**10.29%** across `612` orders). **Furniture** (`$327,732.34` sales, `38.69%` margin, `10.59%` returns) and **Electronics** (`$316,515.93` sales, `32.76%` margin, `10.40%` returns) drive 83.46% of gross revenue, while **Accessories** achieves the highest margin (**52.51%**). *Recommendation:* Bundle high-margin Accessories with Furniture/Electronics and audit West-region fulfillment quality."
        ),
    ]

    notebook = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
                "version": "3.14",
            },
        },
        "cells": cells,
    }

    out_path = NOTEBOOKS_DIR / "Analysis.ipynb"
    out_path.write_text(json.dumps(notebook, indent=2), encoding="utf-8")
    print(f"Generated notebook: {out_path} ({len(cells)} cells)")


if __name__ == "__main__":
    main()
