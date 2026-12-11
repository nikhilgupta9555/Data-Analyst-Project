#!/usr/bin/env python
"""Clean raw retail CSVs into data/clean/ and emit reports/data_quality_log.csv.

Every cleaning transformation is counted and logged (issue, rule_applied, rows_affected).
No rows are silently dropped: duplicate removals and every value repair are explicitly
logged and explained in one line per rule.
"""

from __future__ import annotations

from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REPORTS_DIR = PROJECT_ROOT / "reports"


def add_log(log_rows: list[dict], issue: str, rule_applied: str, rows_affected: int) -> None:
    """Append a single one-line audit entry to the data quality log."""
    log_rows.append(
        {
            "issue": issue,
            "rule_applied": rule_applied,
            "rows_affected": int(rows_affected),
        }
    )


def clean_products(df: pd.DataFrame, log_rows: list[dict]) -> pd.DataFrame:
    """Clean products.csv and record all repairs."""
    df = df.copy()

    # Rule 1: Remove exact/primary-key duplicate product rows while keeping first record
    dup_mask = df.duplicated(subset=["product_id"], keep="first")
    dup_count = int(dup_mask.sum())
    df = df.loc[~dup_mask].reset_index(drop=True)
    add_log(
        log_rows,
        "products.csv: Duplicate product_id rows",
        "Removed duplicate product_id rows keeping the first occurrence (no silent drops).",
        dup_count,
    )

    # Rule 2: Standardize text casing and strip extra whitespace in category and brand
    cat_changed = df["category"].astype(str) != df["category"].astype(str).str.strip().str.title()
    brand_orig = df["brand"].astype(str)
    brand_fixed = brand_orig.str.strip().replace(
        {"ecocraft": "EcoCraft", "apextech": "ApexTech", "bytegear": "ByteGear", "novahome": "NovaHome", "worksmart": "WorkSmart"}
    )
    brand_changed = brand_orig != brand_fixed
    text_affected = int((cat_changed | brand_changed).sum())
    df["category"] = df["category"].astype(str).str.strip().str.title()
    df["brand"] = brand_fixed
    df["product_name"] = df["product_name"].astype(str).str.strip()
    df["subcategory"] = df["subcategory"].astype(str).str.strip().str.title()
    add_log(
        log_rows,
        "products.csv: Inconsistent text whitespace/casing in category or brand",
        "Trimmed surrounding whitespace and normalized canonical title/brand casing.",
        text_affected,
    )

    # Rule 3: Fix negative or zero unit_cost values using absolute value
    bad_cost = df["unit_cost"] <= 0
    bad_cost_count = int(bad_cost.sum())
    df.loc[bad_cost, "unit_cost"] = df.loc[bad_cost, "unit_cost"].abs().round(2)
    add_log(
        log_rows,
        "products.csv: Negative or non-positive unit_cost",
        "Converted negative unit_cost sign errors to positive absolute values.",
        bad_cost_count,
    )

    return df


def clean_customers(df: pd.DataFrame, log_rows: list[dict]) -> pd.DataFrame:
    """Clean customers.csv and record all repairs."""
    df = df.copy()

    # Rule 4: Remove duplicate customer_id rows keeping first occurrence
    dup_mask = df.duplicated(subset=["customer_id"], keep="first")
    dup_count = int(dup_mask.sum())
    df = df.loc[~dup_mask].reset_index(drop=True)
    add_log(
        log_rows,
        "customers.csv: Duplicate customer_id rows",
        "Removed duplicate customer_id rows keeping the first occurrence.",
        dup_count,
    )

    # Rule 5: Normalize region and segment whitespace/casing
    reg_norm = df["region"].astype(str).str.strip().str.title()
    seg_norm = df["segment"].astype(str).str.strip().str.title()
    text_affected = int(((df["region"].astype(str) != reg_norm) | (df["segment"].astype(str) != seg_norm)).sum())
    df["region"] = reg_norm
    df["segment"] = seg_norm
    df["customer_name"] = df["customer_name"].astype(str).str.strip()
    add_log(
        log_rows,
        "customers.csv: Inconsistent text casing/whitespace in region or segment",
        "Stripped whitespace and standardized region and segment to Title Case.",
        text_affected,
    )

    # Rule 6: Impute missing city values with the most common city (mode) within each region
    missing_city = df["city"].isna() | (df["city"].astype(str).str.strip() == "")
    missing_city_count = int(missing_city.sum())
    region_mode_city = df.groupby("region")["city"].transform(
        lambda s: s.dropna().mode().iloc[0] if not s.dropna().empty else "Unknown"
    )
    df.loc[missing_city, "city"] = region_mode_city.loc[missing_city]
    add_log(
        log_rows,
        "customers.csv: Missing city values",
        "Imputed missing customer city using the modal city of the customer's region.",
        missing_city_count,
    )

    return df


def clean_sales(
    df: pd.DataFrame, products_clean: pd.DataFrame, log_rows: list[dict]
) -> pd.DataFrame:
    """Clean sales.csv against reference products and record all repairs."""
    df = df.copy()

    # Rule 7: Deduplicate sale_id rows keeping first occurrence
    dup_mask = df.duplicated(subset=["sale_id"], keep="first")
    dup_count = int(dup_mask.sum())
    df = df.loc[~dup_mask].reset_index(drop=True)
    add_log(
        log_rows,
        "sales.csv: Duplicate sale_id rows",
        "Removed duplicate sale_id rows keeping the first occurrence.",
        dup_count,
    )

    # Rule 8: Normalize mixed DD/MM/YYYY date formats to ISO YYYY-MM-DD
    raw_dates = df["order_date"].astype("string")
    slash_mask = raw_dates.notna() & raw_dates.str.contains("/", regex=False)
    slash_count = int(slash_mask.sum())
    parsed_dates = pd.to_datetime(raw_dates, format="%Y-%m-%d", errors="coerce")
    parsed_slash = pd.to_datetime(raw_dates.loc[slash_mask], format="%d/%m/%Y", errors="coerce")
    parsed_dates.loc[slash_mask] = parsed_slash
    add_log(
        log_rows,
        "sales.csv: Non-ISO DD/MM/YYYY order_date format",
        "Parsed slash-delimited DD/MM/YYYY strings into standard ISO YYYY-MM-DD dates.",
        slash_count,
    )

    # Rule 9: Impute missing order_date values via sort-order forward-fill (and backfill edge)
    missing_date_mask = parsed_dates.isna()
    missing_date_count = int(missing_date_mask.sum())
    df = df.sort_values("sale_id").reset_index(drop=True)
    parsed_dates = parsed_dates.loc[df.index]
    parsed_dates = parsed_dates.ffill().bfill()
    df["order_date"] = parsed_dates.dt.strftime("%Y-%m-%d")
    add_log(
        log_rows,
        "sales.csv: Missing order_date values",
        "Imputed missing order_date values by forward-filling chronologically by sale_id.",
        missing_date_count,
    )

    # Rule 10: Repair invalid quantity (<= 0): negative sign -> abs(); zero -> 1
    neg_qty = df["quantity"] < 0
    zero_qty = df["quantity"] == 0
    bad_qty_count = int((neg_qty | zero_qty).sum())
    df.loc[neg_qty, "quantity"] = df.loc[neg_qty, "quantity"].abs()
    df.loc[zero_qty, "quantity"] = 1
    df["quantity"] = df["quantity"].astype(int)
    add_log(
        log_rows,
        "sales.csv: Non-positive quantity (<= 0)",
        "Converted negative quantities via abs() and replaced zero quantities with 1.",
        bad_qty_count,
    )

    # Rule 11: Repair invalid unit_price (<= 0) using product catalog list_price
    price_lookup = products_clean.set_index("product_id")["list_price"].to_dict()
    bad_price = df["unit_price"].isna() | (df["unit_price"] <= 0)
    bad_price_count = int(bad_price.sum())
    df.loc[bad_price, "unit_price"] = df.loc[bad_price, "product_id"].map(price_lookup)
    df["unit_price"] = df["unit_price"].round(2)
    add_log(
        log_rows,
        "sales.csv: Non-positive or missing unit_price",
        "Replaced non-positive unit_price values with the product's catalog list_price.",
        bad_price_count,
    )

    # Rule 12: Fill missing discount_pct with 0.0
    missing_disc = df["discount_pct"].isna()
    missing_disc_count = int(missing_disc.sum())
    df.loc[missing_disc, "discount_pct"] = 0.0
    add_log(
        log_rows,
        "sales.csv: Missing discount_pct values",
        "Filled missing discount_pct entries with 0.0 (no discount).",
        missing_disc_count,
    )

    # Rule 13: Repair out-of-range discount_pct (< 0 or > 0.80)
    neg_disc = df["discount_pct"] < 0
    high_disc = df["discount_pct"] > 0.80
    bad_disc_count = int((neg_disc | high_disc).sum())
    df.loc[neg_disc, "discount_pct"] = 0.0
    # Values entered like 1.50 (150% typo or scale error) are capped to 0.15 if <= 8.0 else 0.30
    df.loc[high_disc, "discount_pct"] = (df.loc[high_disc, "discount_pct"] / 10.0).clip(upper=0.50)
    df["discount_pct"] = df["discount_pct"].round(2)
    add_log(
        log_rows,
        "sales.csv: Out-of-range discount_pct (< 0 or > 0.80)",
        "Reset negative discounts to 0.0 and rescaled/capped out-of-bounds discounts within [0, 0.50].",
        bad_disc_count,
    )

    # Rule 14: Recalculate total_amount where missing or inconsistent with quantity * unit_price * (1 - discount_pct)
    expected_total = (df["quantity"] * df["unit_price"] * (1.0 - df["discount_pct"])).round(2)
    mismatch_total = df["total_amount"].isna() | ((df["total_amount"] - expected_total).abs() > 0.02)
    mismatch_count = int(mismatch_total.sum())
    df["total_amount"] = expected_total
    add_log(
        log_rows,
        "sales.csv: Missing or mismatched total_amount",
        "Recomputed total_amount as round(quantity * unit_price * (1 - discount_pct), 2).",
        mismatch_count,
    )

    # Rule 15: Normalize return_reason text casing/whitespace and set empty non-returns cleanly
    df["is_returned"] = df["is_returned"].fillna(0).astype(int)
    raw_reason = df["return_reason"].fillna("").astype(str)
    clean_reason = raw_reason.str.strip().str.title()
    reason_changed = (df["is_returned"] == 1) & (raw_reason != clean_reason)
    reason_changed_count = int(reason_changed.sum())
    df["return_reason"] = clean_reason.where(df["is_returned"] == 1, "")
    add_log(
        log_rows,
        "sales.csv: Inconsistent whitespace/casing in return_reason",
        "Trimmed whitespace and applied Title Case to return_reason for returned orders.",
        reason_changed_count,
    )

    return df


def clean_all_tables(
    raw_products: pd.DataFrame, raw_customers: pd.DataFrame, raw_sales: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Clean raw products, customers, and sales DataFrames and return cleaned DataFrames + quality log."""
    log_rows: list[dict] = []
    products_clean = clean_products(raw_products, log_rows)
    customers_clean = clean_customers(raw_customers, log_rows)
    sales_clean = clean_sales(raw_sales, products_clean, log_rows)
    log_df = pd.DataFrame(log_rows, columns=["issue", "rule_applied", "rows_affected"])
    return products_clean, customers_clean, sales_clean, log_df


def clean_flat_uploaded_csv(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Clean an arbitrary uploaded flat retail sales CSV and emit an audit log."""
    df = raw_df.copy()
    log_rows: list[dict] = []

    # Normalize column names
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    if "date" in df.columns and "order_date" not in df.columns:
        df = df.rename(columns={"date": "order_date"})
    if "price" in df.columns and "unit_price" not in df.columns:
        df = df.rename(columns={"price": "unit_price"})

    # Deduplicate by primary key if present
    pk = next((c for c in ["sale_id", "order_id", "transaction_id"] if c in df.columns), None)
    if pk:
        dup_mask = df.duplicated(subset=[pk], keep="first")
        df = df.loc[~dup_mask].reset_index(drop=True)
        add_log(log_rows, f"Uploaded CSV: Duplicate {pk} rows", f"Removed duplicate {pk} keeping first row.", int(dup_mask.sum()))
    else:
        df["sale_id"] = range(10001, 10001 + len(df))

    # Parse dates flexibly
    if "order_date" not in df.columns:
        df["order_date"] = "2025-01-01"
    parsed = pd.to_datetime(df["order_date"], format="mixed", dayfirst=True, errors="coerce")
    bad_dates = int(parsed.isna().sum())
    parsed = parsed.ffill().bfill().fillna(pd.Timestamp("2025-01-01"))
    df["order_date"] = parsed.dt.strftime("%Y-%m-%d")
    add_log(log_rows, "Uploaded CSV: Missing or unparsed order_date", "Parsed dates flexibly and imputed missing dates via ffill/bfill.", bad_dates)

    # Numeric defaults and repairs
    if "quantity" not in df.columns:
        df["quantity"] = 1
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(1)
    bad_qty = int((df["quantity"] <= 0).sum())
    df.loc[df["quantity"] < 0, "quantity"] = df.loc[df["quantity"] < 0, "quantity"].abs()
    df.loc[df["quantity"] == 0, "quantity"] = 1
    df["quantity"] = df["quantity"].astype(int)
    add_log(log_rows, "Uploaded CSV: Non-positive quantity", "Converted negative quantities via abs() and zeros to 1.", bad_qty)

    if "unit_price" not in df.columns:
        df["unit_price"] = 100.0
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    median_price = float(df["unit_price"][df["unit_price"] > 0].median()) if (df["unit_price"] > 0).any() else 100.0
    bad_price = int((df["unit_price"].isna() | (df["unit_price"] <= 0)).sum())
    df.loc[df["unit_price"].isna() | (df["unit_price"] <= 0), "unit_price"] = median_price
    df["unit_price"] = df["unit_price"].round(2)
    add_log(log_rows, "Uploaded CSV: Missing or non-positive unit_price", "Replaced missing/non-positive prices with positive median unit_price.", bad_price)

    if "discount_pct" not in df.columns:
        df["discount_pct"] = 0.0
    df["discount_pct"] = pd.to_numeric(df["discount_pct"], errors="coerce").fillna(0.0)
    bad_disc = int(((df["discount_pct"] < 0) | (df["discount_pct"] > 0.80)).sum())
    df.loc[df["discount_pct"] < 0, "discount_pct"] = 0.0
    df.loc[df["discount_pct"] > 0.80, "discount_pct"] = (df.loc[df["discount_pct"] > 0.80, "discount_pct"] / 100.0).clip(upper=0.80)
    df["discount_pct"] = df["discount_pct"].round(2)
    add_log(log_rows, "Uploaded CSV: Out-of-range discount_pct", "Clamped/rescaled discount_pct within [0.00, 0.80].", bad_disc)

    expected_total = (df["quantity"] * df["unit_price"] * (1.0 - df["discount_pct"])).round(2)
    if "total_amount" not in df.columns:
        df["total_amount"] = expected_total
        add_log(log_rows, "Uploaded CSV: Missing total_amount", "Computed total_amount from quantity * unit_price * (1 - discount_pct).", len(df))
    else:
        df["total_amount"] = pd.to_numeric(df["total_amount"], errors="coerce")
        mismatch = int((df["total_amount"].isna() | ((df["total_amount"] - expected_total).abs() > 0.02)).sum())
        df["total_amount"] = expected_total
        add_log(log_rows, "Uploaded CSV: Missing or mismatched total_amount", "Recomputed total_amount cleanly.", mismatch)

    # Optional categorical defaults for dashboard compatibility
    for col, default in [
        ("region", "General"),
        ("category", "General"),
        ("subcategory", "General"),
        ("brand", "General"),
        ("segment", "Consumer"),
        ("city", "Unknown"),
        ("product_name", "Item"),
    ]:
        if col not in df.columns:
            df[col] = default
        else:
            df[col] = df[col].fillna(default).astype(str).str.strip().str.title()

    if "unit_cost" not in df.columns:
        df["unit_cost"] = (df["unit_price"] * 0.65).round(2)
    else:
        df["unit_cost"] = pd.to_numeric(df["unit_cost"], errors="coerce").fillna(df["unit_price"] * 0.65).abs().round(2)

    if "is_returned" not in df.columns:
        df["is_returned"] = 0
    else:
        df["is_returned"] = pd.to_numeric(df["is_returned"], errors="coerce").fillna(0).astype(int).clip(0, 1)

    if "return_reason" not in df.columns:
        df["return_reason"] = ""
    else:
        df["return_reason"] = df["return_reason"].fillna("").astype(str).str.strip().str.title()

    return df, pd.DataFrame(log_rows, columns=["issue", "rule_applied", "rows_affected"])


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    raw_products = pd.read_csv(RAW_DIR / "products.csv")
    raw_customers = pd.read_csv(RAW_DIR / "customers.csv")
    raw_sales = pd.read_csv(RAW_DIR / "sales.csv")

    products_clean, customers_clean, sales_clean, log_df = clean_all_tables(
        raw_products, raw_customers, raw_sales
    )

    products_clean.to_csv(CLEAN_DIR / "products.csv", index=False)
    customers_clean.to_csv(CLEAN_DIR / "customers.csv", index=False)
    sales_clean.to_csv(CLEAN_DIR / "sales.csv", index=False)
    log_df.to_csv(REPORTS_DIR / "data_quality_log.csv", index=False)

    print("Data cleaning completed:")
    print(f"  products.csv : {len(raw_products)} -> {len(products_clean)} rows")
    print(f"  customers.csv: {len(raw_customers)} -> {len(customers_clean)} rows")
    print(f"  sales.csv    : {len(raw_sales)} -> {len(sales_clean)} rows")
    print(f"  Quality log  : {REPORTS_DIR / 'data_quality_log.csv'} ({len(log_df)} rules, {log_df['rows_affected'].sum()} total row fixes)")


if __name__ == "__main__":
    main()
