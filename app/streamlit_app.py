"""Dynamic Interactive Sales Performance Dashboard built with Streamlit & Altair.

Supports:
1. Default audited warehouse data (`data/clean/*.csv`).
2. Live raw CSV upload with automatic cleaning + data quality audit log.
3. Live synthetic dataset generation with custom seed and order count.
4. Interactive Altair charts, dynamic dimension/metric selectors, date-range filters,
   a Discount-Cap What-If simulator, and CSV exports.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REPORTS_DIR = PROJECT_ROOT / "reports"

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def _load_src_module(module_name: str, filename: str):
    """Import numbered pipeline modules (e.g. 01_generate_data.py) cleanly."""
    spec = importlib.util.spec_from_file_location(module_name, PROJECT_ROOT / "src" / filename)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


gen_mod = _load_src_module("generate_data_mod", "01_generate_data.py")
clean_mod = _load_src_module("clean_data_mod", "02_clean_data.py")

st.set_page_config(page_title="Sales Performance Dashboard", layout="wide")


def enrich_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Compute derived time, profit, and discount tier columns."""
    out = df.copy()
    out["order_dt"] = pd.to_datetime(out["order_date"])
    out["year_month"] = out["order_dt"].dt.to_period("M").astype(str)
    out["total_cost"] = (out["quantity"] * out["unit_cost"]).round(2)
    out["gross_profit"] = (out["total_amount"] - out["total_cost"]).round(2)
    out["net_sales_contrib"] = out["total_amount"].where(out["is_returned"] == 0, 0.0)
    out["discount_tier"] = out["discount_pct"].apply(
        lambda d: "No Discount (0%)"
        if d == 0
        else ("Low (1-10%)" if d <= 0.10 else ("Medium (15%)" if d <= 0.15 else "High (20%+)"))
    )
    return out


@st.cache_data
def load_default_warehouse() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load audited cleaned CSVs from data/clean/ and the quality log."""
    sales = pd.read_csv(CLEAN_DIR / "sales.csv", keep_default_na=False)
    products = pd.read_csv(CLEAN_DIR / "products.csv")
    customers = pd.read_csv(CLEAN_DIR / "customers.csv")
    merged = sales.merge(products, on="product_id", how="left").merge(customers, on="customer_id", how="left")
    log_path = REPORTS_DIR / "data_quality_log.csv"
    quality_log = pd.read_csv(log_path) if log_path.exists() else pd.DataFrame(columns=["issue", "rule_applied", "rows_affected"])
    return enrich_dataframe(merged), quality_log


@st.cache_data
def generate_live_dataset(seed: int, n_orders: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Generate and clean a custom synthetic dataset in memory."""
    raw_p, raw_c, raw_s = gen_mod.generate_dataset(seed=seed, n_orders=n_orders, write_files=False)
    p_clean, c_clean, s_clean, log_df = clean_mod.clean_all_tables(raw_p, raw_c, raw_s)
    merged = s_clean.merge(p_clean, on="product_id", how="left").merge(c_clean, on="customer_id", how="left")
    return enrich_dataframe(merged), log_df


def main() -> None:
    st.title("Sales Performance Dashboard")

    # Sidebar: Dynamic Data Source Mode
    st.sidebar.header("1. Data Source")
    source_mode = st.sidebar.radio(
        "Choose dataset mode",
        ["Default Warehouse (data/clean/)", "Upload Custom CSV", "Live Synthetic Generator"],
        index=0,
    )

    data_caption = (
        "Data Source: Cleaned synthetic retail dataset (`data/clean/sales.csv`, joined with "
        "`data/clean/products.csv` and `data/clean/customers.csv`; seed=42, FY 2025)."
    )

    if source_mode == "Upload Custom CSV":
        uploaded = st.sidebar.file_uploader("Upload a retail sales CSV", type=["csv"])
        if uploaded is None:
            st.info("Upload any retail sales CSV in the sidebar (or switch back to Default Warehouse) to clean and analyze it live.")
            return
        raw_df = pd.read_csv(uploaded)
        cleaned_df, quality_log = clean_mod.clean_flat_uploaded_csv(raw_df)
        df = enrich_dataframe(cleaned_df)
        data_caption = f"Data Source: Uploaded CSV `{uploaded.name}` ({len(raw_df):,} raw rows -> {len(df):,} cleaned rows)."
    elif source_mode == "Live Synthetic Generator":
        seed_val = int(st.sidebar.number_input("Random Seed", min_value=1, max_value=99999, value=42, step=1))
        n_orders_val = int(st.sidebar.slider("Number of Orders", min_value=200, max_value=5000, value=2000, step=200))
        df, quality_log = generate_live_dataset(seed_val, n_orders_val)
        data_caption = f"Data Source: Live in-memory synthetic dataset (`seed={seed_val}`, `{n_orders_val:,}` unique orders)."
    else:
        df, quality_log = load_default_warehouse()

    st.caption(data_caption)

    # Sidebar: Dynamic Filters
    st.sidebar.header("2. Dynamic Filters")
    min_dt = df["order_dt"].min().date()
    max_dt = df["order_dt"].max().date()
    date_range = st.sidebar.date_input("Order Date Range", value=(min_dt, max_dt), min_value=min_dt, max_value=max_dt)
    start_dt, end_dt = (date_range[0], date_range[1]) if isinstance(date_range, (tuple, list)) and len(date_range) == 2 else (min_dt, max_dt)

    regions = sorted(df["region"].unique().tolist())
    selected_regions = st.sidebar.multiselect("Region", options=regions, default=regions)

    categories = sorted(df["category"].unique().tolist())
    selected_categories = st.sidebar.multiselect("Product Category", options=categories, default=categories)

    segments = sorted(df["segment"].unique().tolist())
    selected_segments = st.sidebar.multiselect("Customer Segment", options=segments, default=segments)

    tiers = ["No Discount (0%)", "Low (1-10%)", "Medium (15%)", "High (20%+)"]
    available_tiers = [t for t in tiers if t in df["discount_tier"].unique()]
    selected_tiers = st.sidebar.multiselect("Discount Tier", options=available_tiers, default=available_tiers)

    return_filter = st.sidebar.radio("Return Status", ["All Orders", "Kept Only", "Returned Only"], horizontal=True)

    filtered = df[
        (df["order_dt"].dt.date >= start_dt)
        & (df["order_dt"].dt.date <= end_dt)
        & df["region"].isin(selected_regions)
        & df["category"].isin(selected_categories)
        & df["segment"].isin(selected_segments)
        & df["discount_tier"].isin(selected_tiers)
    ]
    if return_filter == "Kept Only":
        filtered = filtered[filtered["is_returned"] == 0]
    elif return_filter == "Returned Only":
        filtered = filtered[filtered["is_returned"] == 1]

    if filtered.empty:
        st.warning("No transactions match the selected filters. Please broaden your selection.")
        return

    # 4 Dynamic KPI Tiles
    gross_sales = float(filtered["total_amount"].sum())
    net_sales = float(filtered["net_sales_contrib"].sum())
    gross_profit = float(filtered["gross_profit"].sum())
    profit_margin = (100.0 * gross_profit / gross_sales) if gross_sales else 0.0
    aov = float(filtered["total_amount"].mean())
    return_rate = 100.0 * float(filtered["is_returned"].mean())

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Gross Sales", f"${gross_sales:,.2f}", f"{len(filtered):,} orders | {int(filtered['quantity'].sum()):,} units")
    k2.metric("Net Sales (Excl. Returns)", f"${net_sales:,.2f}", f"Profit Margin: {profit_margin:.2f}%")
    k3.metric("Average Order Value", f"${aov:,.2f}", f"Gross Profit: ${gross_profit:,.2f}")
    k4.metric("Return Rate", f"{return_rate:.2f}%", f"{int(filtered['is_returned'].sum()):,} returned orders", delta_color="inverse")

    st.divider()

    tab_overview, tab_products, tab_returns, tab_data = st.tabs(
        ["Overview & Dynamic Breakdown", "Top Products & Margin", "Returns & What-If Simulator", "Data Quality & Explorer"]
    )

    with tab_overview:
        c_left, c_right = st.columns(2)
        with c_left:
            st.subheader("1. Monthly Sales Trend (Interactive)")
            monthly = (
                filtered.groupby("year_month", as_index=False)
                .agg(
                    orders=("sale_id", "count"),
                    Gross_Sales=("total_amount", "sum"),
                    Net_Sales=("net_sales_contrib", "sum"),
                )
                .sort_values("year_month")
            )
            monthly_melt = monthly.melt(
                id_vars=["year_month", "orders"],
                value_vars=["Gross_Sales", "Net_Sales"],
                var_name="Series",
                value_name="Amount",
            )
            line_chart = (
                alt.Chart(monthly_melt)
                .mark_line(point=True, strokeWidth=2.5)
                .encode(
                    x=alt.X("year_month:N", title="Month (YYYY-MM)"),
                    y=alt.Y("Amount:Q", title="Sales ($)"),
                    color=alt.Color("Series:N", scale=alt.Scale(domain=["Gross_Sales", "Net_Sales"], range=["#1F4E78", "#2E8B57"])),
                    tooltip=["year_month:N", "Series:N", alt.Tooltip("Amount:Q", format="$,.2f"), "orders:Q"],
                )
                .properties(height=340)
            )
            st.altair_chart(line_chart, use_container_width=True)

        with c_right:
            st.subheader("2. Dynamic Dimension & Metric Explorer")
            sel1, sel2 = st.columns(2)
            group_dim = sel1.selectbox(
                "Group By",
                ["region", "category", "subcategory", "brand", "segment", "city"],
                index=0,
            )
            metric_choice = sel2.selectbox(
                "Metric",
                ["Gross Sales ($)", "Net Sales ($)", "Gross Profit ($)", "Orders", "Return Rate (%)"],
                index=0,
            )
            grouped = filtered.groupby(group_dim, as_index=False).agg(
                gross_sales=("total_amount", "sum"),
                net_sales=("net_sales_contrib", "sum"),
                gross_profit=("gross_profit", "sum"),
                orders=("sale_id", "count"),
                return_rate_pct=("is_returned", lambda s: round(100.0 * s.mean(), 2)),
            )
            metric_map = {
                "Gross Sales ($)": ("gross_sales", "$,.2f"),
                "Net Sales ($)": ("net_sales", "$,.2f"),
                "Gross Profit ($)": ("gross_profit", "$,.2f"),
                "Orders": ("orders", ",d"),
                "Return Rate (%)": ("return_rate_pct", ".2f"),
            }
            col_name, fmt = metric_map[metric_choice]
            bar_chart = (
                alt.Chart(grouped)
                .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4, color="#2E75B6")
                .encode(
                    x=alt.X(f"{group_dim}:N", sort="-y", title=group_dim.title()),
                    y=alt.Y(f"{col_name}:Q", title=metric_choice),
                    tooltip=[
                        f"{group_dim}:N",
                        alt.Tooltip("gross_sales:Q", title="Gross Sales", format="$,.2f"),
                        alt.Tooltip("gross_profit:Q", title="Gross Profit", format="$,.2f"),
                        "orders:Q",
                        alt.Tooltip("return_rate_pct:Q", title="Return Rate %", format=".2f"),
                    ],
                )
                .properties(height=280)
            )
            st.altair_chart(bar_chart, use_container_width=True)

    with tab_products:
        top_n = st.slider("Show Top N Products", min_value=5, max_value=25, value=10, step=1)
        prod_df = (
            filtered.groupby(["product_name", "category"], as_index=False)
            .agg(
                orders=("sale_id", "count"),
                units=("quantity", "sum"),
                gross_sales=("total_amount", "sum"),
                gross_profit=("gross_profit", "sum"),
                return_rate_pct=("is_returned", lambda s: round(100.0 * s.mean(), 2)),
            )
            .sort_values("gross_sales", ascending=False)
            .head(top_n)
        )
        prod_chart = (
            alt.Chart(prod_df)
            .mark_bar()
            .encode(
                y=alt.Y("product_name:N", sort="-x", title="Product"),
                x=alt.X("gross_sales:Q", title="Gross Sales ($)"),
                color=alt.Color("category:N", title="Category"),
                tooltip=[
                    "product_name:N",
                    "category:N",
                    alt.Tooltip("gross_sales:Q", format="$,.2f"),
                    alt.Tooltip("gross_profit:Q", format="$,.2f"),
                    "units:Q",
                    "return_rate_pct:Q",
                ],
            )
            .properties(height=max(300, top_n * 26))
        )
        st.altair_chart(prod_chart, use_container_width=True)

    with tab_returns:
        st.subheader("3. Problem Area: Return Rate (%) & Lost Revenue by Discount Tier")
        tier_order = ["No Discount (0%)", "Low (1-10%)", "Medium (15%)", "High (20%+)"]
        tier_df = filtered.groupby("discount_tier", as_index=False).agg(
            orders=("sale_id", "count"),
            returned_orders=("is_returned", "sum"),
            return_rate_pct=("is_returned", lambda s: round(100.0 * s.mean(), 2)),
            gross_sales=("total_amount", "sum"),
            lost_revenue=("total_amount", lambda s: round(s[filtered.loc[s.index, "is_returned"] == 1].sum(), 2)),
        )
        tier_chart = (
            alt.Chart(tier_df)
            .mark_bar(color="#C0392B")
            .encode(
                x=alt.X("discount_tier:N", sort=tier_order, title="Discount Tier"),
                y=alt.Y("return_rate_pct:Q", title="Return Rate (%)"),
                tooltip=[
                    "discount_tier:N",
                    "orders:Q",
                    "returned_orders:Q",
                    alt.Tooltip("return_rate_pct:Q", format=".2f"),
                    alt.Tooltip("lost_revenue:Q", title="Lost Revenue", format="$,.2f"),
                ],
            )
            .properties(height=300)
        )
        st.altair_chart(tier_chart, use_container_width=True)

        st.subheader("What-If Simulator: Impact of Capping Deep Discounts")
        sim1, sim2 = st.columns(2)
        cap_pct = sim1.slider("Simulate Discount Cap (%)", min_value=5, max_value=25, value=15, step=5)
        target_ret_pct = sim2.slider("Expected Return Rate at Cap (%)", min_value=3.0, max_value=15.0, value=6.8, step=0.2)

        affected = filtered[filtered["discount_pct"] > (cap_pct / 100.0)]
        actual_lost = float(affected.loc[affected["is_returned"] == 1, "total_amount"].sum())
        projected_lost = float(affected["total_amount"].sum()) * (target_ret_pct / 100.0)
        recovered_rev = max(0.0, actual_lost - projected_lost)

        s1, s2, s3 = st.columns(3)
        s1.metric("Affected High-Discount Orders", f"{len(affected):,}")
        s2.metric("Current Lost Revenue (Affected)", f"${actual_lost:,.2f}")
        s3.metric("Projected Revenue Recovered", f"${recovered_rev:,.2f}", f"+{(100.0 * recovered_rev / net_sales):.2f}% Net Sales" if net_sales else None)

    with tab_data:
        st.subheader("Live Data Quality Audit Log")
        st.dataframe(quality_log, use_container_width=True, hide_index=True)

        st.subheader("Filtered Transactions Explorer")
        search_txt = st.text_input("Search product, customer, city, or return reason")
        view_df = filtered
        if search_txt.strip():
            mask = (
                view_df["product_name"].astype(str).str.contains(search_txt, case=False, na=False)
                | view_df["city"].astype(str).str.contains(search_txt, case=False, na=False)
                | view_df["return_reason"].astype(str).str.contains(search_txt, case=False, na=False)
            )
            view_df = view_df[mask]

        st.dataframe(view_df.head(500), use_container_width=True, hide_index=True)
        dl1, dl2 = st.columns(2)
        dl1.download_button(
            "Download Filtered Data (CSV)",
            data=view_df.to_csv(index=False).encode("utf-8"),
            file_name="filtered_sales_clean.csv",
            mime="text/csv",
        )
        dl2.download_button(
            "Download Data Quality Log (CSV)",
            data=quality_log.to_csv(index=False).encode("utf-8"),
            file_name="data_quality_log.csv",
            mime="text/csv",
        )


if __name__ == "__main__":
    main()
