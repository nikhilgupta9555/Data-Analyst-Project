#!/usr/bin/env python
"""Compute retail KPIs from cleaned data into reports/kpis.json and export 4 PNG charts.

Assumptions:
1. Gross Sales is the sum of total_amount across all cleaned orders (including later returns).
2. Net Sales excludes returned orders (is_returned == 0).
3. Gross Profit is computed as total_amount - (quantity * unit_cost) on all orders.
4. High discount tiers (>= 20%) represent the operational problem area driving return rates.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

# Ensure Matplotlib uses a writable config/cache directory on Windows
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "mpl_config"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REPORTS_DIR = PROJECT_ROOT / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"


def load_merged_data() -> pd.DataFrame:
    """Load cleaned CSVs and join fact rows with product and customer dimensions."""
    products = pd.read_csv(CLEAN_DIR / "products.csv")
    customers = pd.read_csv(CLEAN_DIR / "customers.csv")
    sales = pd.read_csv(CLEAN_DIR / "sales.csv", keep_default_na=False)

    df = sales.merge(products, on="product_id", how="left").merge(customers, on="customer_id", how="left")
    df["order_dt"] = pd.to_datetime(df["order_date"])
    df["year_month"] = df["order_dt"].dt.to_period("M").astype(str)
    df["total_cost"] = (df["quantity"] * df["unit_cost"]).round(2)
    df["gross_profit"] = (df["total_amount"] - df["total_cost"]).round(2)

    def assign_discount_tier(disc: float) -> str:
        if disc == 0:
            return "No Discount (0%)"
        if disc <= 0.10:
            return "Low (1-10%)"
        if disc <= 0.15:
            return "Medium (15%)"
        return "High (20%+)"

    df["discount_tier"] = df["discount_pct"].apply(assign_discount_tier)
    return df


def compute_kpis(df: pd.DataFrame) -> dict:
    """Compute summary KPIs and analytical breakdowns."""
    total_orders = int(len(df))
    total_units = int(df["quantity"].sum())
    gross_sales = round(float(df["total_amount"].sum()), 2)
    net_sales = round(float(df.loc[df["is_returned"] == 0, "total_amount"].sum()), 2)
    returned_sales = round(float(df.loc[df["is_returned"] == 1, "total_amount"].sum()), 2)
    returned_orders = int(df["is_returned"].sum())
    return_rate_pct = round(100.0 * returned_orders / total_orders, 2)
    avg_order_value = round(float(df["total_amount"].mean()), 2)
    total_cost = round(float(df["total_cost"].sum()), 2)
    gross_profit = round(gross_sales - total_cost, 2)
    profit_margin_pct = round(100.0 * gross_profit / gross_sales, 2)

    monthly = (
        df.groupby("year_month", as_index=False)
        .agg(
            orders=("sale_id", "count"),
            gross_sales=("total_amount", "sum"),
            net_sales=("total_amount", lambda s: s[df.loc[s.index, "is_returned"] == 0].sum()),
        )
        .sort_values("year_month")
    )
    monthly["gross_sales"] = monthly["gross_sales"].round(2)
    monthly["net_sales"] = monthly["net_sales"].round(2)
    monthly["mom_growth_pct"] = (monthly["gross_sales"].pct_change() * 100.0).round(2)

    by_region = (
        df.groupby("region", as_index=False)
        .agg(
            orders=("sale_id", "count"),
            gross_sales=("total_amount", "sum"),
            avg_order_value=("total_amount", "mean"),
            return_rate_pct=("is_returned", lambda s: 100.0 * s.mean()),
        )
        .sort_values("gross_sales", ascending=False)
    )
    by_region[["gross_sales", "avg_order_value", "return_rate_pct"]] = by_region[
        ["gross_sales", "avg_order_value", "return_rate_pct"]
    ].round(2)

    by_category = (
        df.groupby("category", as_index=False)
        .agg(
            orders=("sale_id", "count"),
            units_sold=("quantity", "sum"),
            gross_sales=("total_amount", "sum"),
            gross_profit=("gross_profit", "sum"),
            return_rate_pct=("is_returned", lambda s: 100.0 * s.mean()),
        )
        .sort_values("gross_sales", ascending=False)
    )
    by_category["profit_margin_pct"] = (
        100.0 * by_category["gross_profit"] / by_category["gross_sales"]
    ).round(2)
    by_category[["gross_sales", "gross_profit", "return_rate_pct"]] = by_category[
        ["gross_sales", "gross_profit", "return_rate_pct"]
    ].round(2)

    tier_order = ["No Discount (0%)", "Low (1-10%)", "Medium (15%)", "High (20%+)"]
    by_discount_tier = (
        df.groupby("discount_tier", as_index=False)
        .agg(
            orders=("sale_id", "count"),
            returned_orders=("is_returned", "sum"),
            return_rate_pct=("is_returned", lambda s: 100.0 * s.mean()),
            gross_sales=("total_amount", "sum"),
            lost_revenue_returns=("total_amount", lambda s: s[df.loc[s.index, "is_returned"] == 1].sum()),
        )
    )
    by_discount_tier["discount_tier"] = pd.Categorical(
        by_discount_tier["discount_tier"], categories=tier_order, ordered=True
    )
    by_discount_tier = by_discount_tier.sort_values("discount_tier")
    by_discount_tier[["return_rate_pct", "gross_sales", "lost_revenue_returns"]] = by_discount_tier[
        ["return_rate_pct", "gross_sales", "lost_revenue_returns"]
    ].round(2)

    top_products = (
        df.groupby(["product_id", "product_name", "category"], as_index=False)
        .agg(orders=("sale_id", "count"), units_sold=("quantity", "sum"), gross_sales=("total_amount", "sum"))
        .sort_values("gross_sales", ascending=False)
        .head(10)
    )
    top_products["gross_sales"] = top_products["gross_sales"].round(2)

    peak_row = monthly.loc[monthly["gross_sales"].idxmax()]
    low_row = monthly.loc[monthly["gross_sales"].idxmin()]

    return {
        "summary": {
            "total_orders": total_orders,
            "total_units_sold": total_units,
            "gross_sales": gross_sales,
            "net_sales": net_sales,
            "returned_sales": returned_sales,
            "returned_orders": returned_orders,
            "return_rate_pct": return_rate_pct,
            "avg_order_value": avg_order_value,
            "total_cost": total_cost,
            "gross_profit": gross_profit,
            "profit_margin_pct": profit_margin_pct,
            "peak_month": str(peak_row["year_month"]),
            "peak_month_sales": float(peak_row["gross_sales"]),
            "lowest_month": str(low_row["year_month"]),
            "lowest_month_sales": float(low_row["gross_sales"]),
            "top_region": str(by_region.iloc[0]["region"]),
            "top_category": str(by_category.iloc[0]["category"]),
        },
        "monthly_trend": [
            {k: (None if pd.isna(v) else v) for k, v in rec.items()}
            for rec in monthly.to_dict(orient="records")
        ],
        "by_region": by_region.to_dict(orient="records"),
        "by_category": by_category.to_dict(orient="records"),
        "by_discount_tier": by_discount_tier.to_dict(orient="records"),
        "top_10_products": top_products.to_dict(orient="records"),
    }


def create_charts(kpis: dict) -> list[Path]:
    """Generate 4 PNG charts with titles, axis labels, and value annotations."""
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid")
    saved: list[Path] = []

    # Chart 1: Monthly Sales Trend (Gross vs Net Sales)
    m_df = pd.DataFrame(kpis["monthly_trend"])
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(m_df["year_month"], m_df["gross_sales"], marker="o", linewidth=2.5, color="#1F4E78", label="Gross Sales")
    ax.plot(m_df["year_month"], m_df["net_sales"], marker="s", linewidth=2.0, linestyle="--", color="#2E8B57", label="Net Sales (Excl. Returns)")
    ax.set_title("Monthly Sales Performance Trend (2025)", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Month (YYYY-MM)", fontsize=11)
    ax.set_ylabel("Sales Amount ($)", fontsize=11)
    ax.tick_params(axis="x", rotation=45)
    ax.legend()
    plt.tight_layout()
    p1 = CHARTS_DIR / "01_monthly_sales_trend.png"
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    saved.append(p1)

    # Chart 2: Gross Sales by Region
    r_df = pd.DataFrame(kpis["by_region"])
    fig, ax = plt.subplots(figsize=(8, 5))
    colors_reg = ["#1F4E78", "#2E75B6", "#5B9BD5", "#9DC3E6"]
    bars = ax.bar(r_df["region"], r_df["gross_sales"], color=colors_reg[: len(r_df)], width=0.55)
    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + h * 0.015, f"${h:,.0f}", ha="center", va="bottom", fontsize=10, fontweight="bold")
    ax.set_title("Gross Sales by Region", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Region", fontsize=11)
    ax.set_ylabel("Gross Sales ($)", fontsize=11)
    ax.set_ylim(0, r_df["gross_sales"].max() * 1.15)
    plt.tight_layout()
    p2 = CHARTS_DIR / "02_sales_by_region.png"
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    saved.append(p2)

    # Chart 3: Gross Sales & Profit by Product Category
    c_df = pd.DataFrame(kpis["by_category"]).sort_values("gross_sales", ascending=True)
    fig, ax = plt.subplots(figsize=(9, 5))
    y = range(len(c_df))
    height = 0.36
    ax.barh([i + height / 2 for i in y], c_df["gross_sales"], height=height, color="#1F4E78", label="Gross Sales")
    ax.barh([i - height / 2 for i in y], c_df["gross_profit"], height=height, color="#2E8B57", label="Gross Profit")
    ax.set_yticks(list(y))
    ax.set_yticklabels(c_df["category"])
    ax.set_title("Gross Sales vs Gross Profit by Product Category", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Amount ($)", fontsize=11)
    ax.set_ylabel("Product Category", fontsize=11)
    ax.legend()
    plt.tight_layout()
    p3 = CHARTS_DIR / "03_sales_by_category.png"
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    saved.append(p3)

    # Chart 4: Problem Area - Return Rate & Lost Revenue by Discount Tier
    d_df = pd.DataFrame(kpis["by_discount_tier"])
    fig, ax1 = plt.subplots(figsize=(9, 5))
    bars = ax1.bar(d_df["discount_tier"], d_df["return_rate_pct"], color="#C0392B", alpha=0.85, width=0.5, label="Return Rate (%)")
    for bar in bars:
        h = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width() / 2, h + 0.4, f"{h:.2f}%", ha="center", va="bottom", fontsize=10, fontweight="bold", color="#922B21")
    ax1.set_title("Problem Area: Return Rate Escalation Across Discount Tiers", fontsize=14, fontweight="bold", pad=12)
    ax1.set_xlabel("Discount Tier", fontsize=11)
    ax1.set_ylabel("Return Rate (%)", fontsize=11, color="#922B21")
    ax1.set_ylim(0, max(d_df["return_rate_pct"].max() * 1.22, 5))

    ax2 = ax1.twinx()
    ax2.plot(d_df["discount_tier"], d_df["lost_revenue_returns"], color="#1F4E78", marker="D", linewidth=2.2, label="Returned Revenue ($)")
    ax2.set_ylabel("Lost Revenue from Returns ($)", fontsize=11, color="#1F4E78")
    plt.tight_layout()
    p4 = CHARTS_DIR / "04_problem_area_returns_discounts.png"
    fig.savefig(p4, dpi=150)
    plt.close(fig)
    saved.append(p4)

    return saved


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    df = load_merged_data()
    kpis = compute_kpis(df)

    kpis_path = REPORTS_DIR / "kpis.json"
    kpis_path.write_text(json.dumps(kpis, indent=2), encoding="utf-8")
    charts = create_charts(kpis)

    print(f"KPIs written to {kpis_path}:")
    for k, v in kpis["summary"].items():
        print(f"  {k}: {v}")
    print(f"Generated {len(charts)} PNG charts in {CHARTS_DIR}")


if __name__ == "__main__":
    main()
