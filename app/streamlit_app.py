"""Interactive Sales Performance Dashboard built with Streamlit.

Run locally:
    streamlit run app/streamlit_app.py
"""

from __future__ import annotations

from pathlib import Path
import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"

st.set_page_config(page_title="Sales Performance Dashboard", layout="wide")


@st.cache_data
def load_data() -> pd.DataFrame:
    """Load cleaned fact and dimension CSVs from data/clean/."""
    sales = pd.read_csv(CLEAN_DIR / "sales.csv", keep_default_na=False)
    products = pd.read_csv(CLEAN_DIR / "products.csv")
    customers = pd.read_csv(CLEAN_DIR / "customers.csv")

    df = sales.merge(products, on="product_id", how="left").merge(customers, on="customer_id", how="left")
    df["order_dt"] = pd.to_datetime(df["order_date"])
    df["year_month"] = df["order_dt"].dt.to_period("M").astype(str)
    df["gross_profit"] = df["total_amount"] - (df["quantity"] * df["unit_cost"])
    df["discount_tier"] = df["discount_pct"].apply(
        lambda d: "No Discount (0%)"
        if d == 0
        else ("Low (1-10%)" if d <= 0.10 else ("Medium (15%)" if d <= 0.15 else "High (20%+)"))
    )
    return df


def main() -> None:
    st.title("Sales Performance Dashboard")
    st.caption(
        "Data Source: Cleaned synthetic retail dataset (`data/clean/sales.csv`, joined with "
        "`data/clean/products.csv` and `data/clean/customers.csv`; seed=42, FY 2025)."
    )

    df = load_data()

    # Sidebar Filters
    st.sidebar.header("Dashboard Filters")
    regions = sorted(df["region"].unique().tolist())
    selected_regions = st.sidebar.multiselect("Region", options=regions, default=regions)

    categories = sorted(df["category"].unique().tolist())
    selected_categories = st.sidebar.multiselect("Product Category", options=categories, default=categories)

    segments = sorted(df["segment"].unique().tolist())
    selected_segments = st.sidebar.multiselect("Customer Segment", options=segments, default=segments)

    months = sorted(df["year_month"].unique().tolist())
    selected_months = st.sidebar.multiselect("Order Month", options=months, default=months)

    filtered = df[
        df["region"].isin(selected_regions)
        & df["category"].isin(selected_categories)
        & df["segment"].isin(selected_segments)
        & df["year_month"].isin(selected_months)
    ]

    if filtered.empty:
        st.warning("No transactions match the selected filters. Please broaden your selection.")
        return

    # 4 KPI Tiles
    gross_sales = filtered["total_amount"].sum()
    net_sales = filtered.loc[filtered["is_returned"] == 0, "total_amount"].sum()
    aov = filtered["total_amount"].mean()
    return_rate = 100.0 * filtered["is_returned"].mean()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Gross Sales", f"${gross_sales:,.2f}", f"{len(filtered):,} orders")
    col2.metric("Net Sales (Excl. Returns)", f"${net_sales:,.2f}")
    col3.metric("Average Order Value", f"${aov:,.2f}")
    col4.metric("Return Rate", f"{return_rate:.2f}%", f"{int(filtered['is_returned'].sum())} returns")

    st.divider()

    # 3 Charts updated dynamically with filters
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("1. Monthly Gross Sales Trend")
        monthly = filtered.groupby("year_month", as_index=False)["total_amount"].sum().sort_values("year_month")
        st.line_chart(monthly.set_index("year_month")["total_amount"])

    with c2:
        st.subheader("2. Gross Sales by Region")
        by_region = filtered.groupby("region", as_index=False)["total_amount"].sum().sort_values("total_amount", ascending=False)
        st.bar_chart(by_region.set_index("region")["total_amount"])

    st.subheader("3. Problem Area: Return Rate (%) by Discount Tier")
    by_tier = (
        filtered.groupby("discount_tier", as_index=False)
        .agg(return_rate_pct=("is_returned", lambda s: round(100.0 * s.mean(), 2)))
    )
    st.bar_chart(by_tier.set_index("discount_tier")["return_rate_pct"])


if __name__ == "__main__":
    main()
