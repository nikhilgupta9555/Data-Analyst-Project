#!/usr/bin/env python
"""Generate deterministic synthetic retail sales datasets into data/raw/.

Synthetic Dataset Design (seed = 42):
- data/raw/products.csv  (35 unique products + 2 duplicate rows = 37 rows)
- data/raw/customers.csv (120 unique customers + 3 duplicate rows = 123 rows)
- data/raw/sales.csv     (2,000 unique transactions + 15 duplicate rows = 2,015 rows)

Injected Data-Quality Problems:
1. Duplicate primary-key rows across products (2), customers (3), sales (15).
2. Missing values: customer city (3), sales order_date (12), sales discount_pct (10),
   sales total_amount (6).
3. Invalid numeric values: negative product unit_cost (2), non-positive sales quantity (8),
   non-positive sales unit_price (6), out-of-range sales discount_pct (8),
   mismatched sales total_amount (6).
4. Inconsistent text & date formats: mixed casing / extra whitespace in category, brand,
   region, segment, return_reason; slash-formatted DD/MM/YYYY order_date entries (10).
"""

from __future__ import annotations

import argparse
from pathlib import Path
import random
import numpy as np
import pandas as pd

SEED = 42
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"


def build_products(rng: np.random.Generator) -> pd.DataFrame:
    """Create 35 realistic retail products across 4 categories."""
    catalog = [
        # Electronics
        ("ProBook 14 Laptop", "Electronics", "Laptops", "ApexTech", 520.0, 749.0),
        ("UltraView 27 Monitor", "Electronics", "Monitors", "ApexTech", 190.0, 299.0),
        ("NoiseFree ANC Headphones", "Electronics", "Audio", "ByteGear", 78.0, 149.0),
        ("SoundPulse Bluetooth Speaker", "Electronics", "Audio", "ByteGear", 42.0, 89.0),
        ("TabMate 11 Tablet", "Electronics", "Tablets", "ApexTech", 240.0, 379.0),
        ("MechKey Pro Keyboard", "Electronics", "Peripherals", "ByteGear", 45.0, 95.0),
        ("Precision Wireless Mouse", "Electronics", "Peripherals", "ByteGear", 18.0, 42.0),
        ("SmartDock USB-C Hub", "Electronics", "Peripherals", "ApexTech", 30.0, 69.0),
        ("StreamCam 4K Webcam", "Electronics", "Peripherals", "ByteGear", 55.0, 119.0),
        # Furniture
        ("ErgoMesh Office Chair", "Furniture", "Chairs", "NovaHome", 135.0, 249.0),
        ("Executive Leather Chair", "Furniture", "Chairs", "NovaHome", 195.0, 349.0),
        ("Standing Desk Dual Motor", "Furniture", "Desks", "NovaHome", 260.0, 449.0),
        ("Compact Writing Desk", "Furniture", "Desks", "WorkSmart", 110.0, 189.0),
        ("5-Tier Modular Bookshelf", "Furniture", "Storage", "NovaHome", 85.0, 159.0),
        ("Mobile File Pedestal", "Furniture", "Storage", "WorkSmart", 72.0, 139.0),
        ("Conference Table 6-Seat", "Furniture", "Tables", "NovaHome", 310.0, 529.0),
        ("Acoustic Desk Divider", "Furniture", "Partitions", "WorkSmart", 48.0, 92.0),
        # Office Supplies
        ("Premium A4 Paper Box (5 Reams)", "Office Supplies", "Paper", "EcoCraft", 16.0, 32.0),
        ("Recycled Legal Pads (12-Pack)", "Office Supplies", "Paper", "EcoCraft", 11.0, 24.0),
        ("Heavy-Duty 3-Ring Binders (6pk)", "Office Supplies", "Binders", "WorkSmart", 14.0, 29.0),
        ("Gel Ink Pens Box (24ct)", "Office Supplies", "Writing", "EcoCraft", 8.0, 19.0),
        ("Dry-Erase Whiteboard Markers", "Office Supplies", "Writing", "WorkSmart", 7.0, 16.0),
        ("Magnetic Glass Whiteboard 48x36", "Office Supplies", "Boards", "WorkSmart", 68.0, 129.0),
        ("Cross-Cut Paper Shredder", "Office Supplies", "Machines", "ApexTech", 58.0, 115.0),
        ("Thermal Label Printer", "Office Supplies", "Machines", "ByteGear", 64.0, 125.0),
        ("Desk Organizer Mesh Tray", "Office Supplies", "Storage", "EcoCraft", 12.0, 26.0),
        # Accessories
        ("Laptop Sleeve 14-inch", "Accessories", "Bags", "EcoCraft", 14.0, 34.0),
        ("Commuter Tech Backpack", "Accessories", "Bags", "ByteGear", 34.0, 74.0),
        ("Braided USB-C Cable 2m (3pk)", "Accessories", "Cables", "ByteGear", 9.0, 22.0),
        ("65W GaN Fast Charger", "Accessories", "Power", "ApexTech", 19.0, 44.0),
        ("Surge Protector 8-Outlet", "Accessories", "Power", "ApexTech", 15.0, 36.0),
        ("Aluminum Laptop Riser", "Accessories", "Stands", "NovaHome", 21.0, 48.0),
        ("Anti-Glare Screen Filter 27", "Accessories", "Filters", "WorkSmart", 22.0, 49.0),
        ("Microfiber Cleaning Kit", "Accessories", "Care", "EcoCraft", 6.0, 15.0),
        ("Cable Management Tray Set", "Accessories", "Stands", "NovaHome", 13.0, 29.0),
    ]

    rows = []
    for idx, (name, cat, subcat, brand, cost, price) in enumerate(catalog, start=101):
        # Slight deterministic variance kept clean
        jitter = round(float(rng.uniform(-0.5, 0.5)), 2)
        rows.append(
            {
                "product_id": idx,
                "product_name": name,
                "category": cat,
                "subcategory": subcat,
                "brand": brand,
                "unit_cost": round(cost + jitter, 2),
                "list_price": round(price + jitter, 2),
            }
        )
    df = pd.DataFrame(rows)

    # Inject inconsistent text formatting (2 rows)
    df.loc[1, "category"] = " electronics "
    df.loc[18, "brand"] = "ecocraft"

    # Inject negative unit_cost (2 rows)
    df.loc[4, "unit_cost"] = -abs(df.loc[4, "unit_cost"])
    df.loc[20, "unit_cost"] = -abs(df.loc[20, "unit_cost"])

    # Inject 2 duplicate rows
    df = pd.concat([df, df.iloc[[0, 10]]], ignore_index=True)
    return df


def build_customers(rng: np.random.Generator) -> pd.DataFrame:
    """Create 120 customers distributed across 4 regions and 3 segments."""
    first_names = [
        "Aarav", "Ananya", "Rohan", "Priya", "Vikram", "Sneha", "Karan", "Meera",
        "Arjun", "Divya", "Siddharth", "Neha", "Rahul", "Pooja", "Aditya", "Kavya",
        "Nikhil", "Ishita", "Varun", "Ritu",
    ]
    last_names = [
        "Sharma", "Patel", "Verma", "Nair", "Iyer", "Mehta", "Gupta", "Reddy",
        "Kulkarni", "Joshi", "Rao", "Das",
    ]
    region_cities = {
        "North": ["Delhi", "Jaipur", "Chandigarh", "Lucknow"],
        "South": ["Bengaluru", "Chennai", "Hyderabad", "Kochi"],
        "East": ["Kolkata", "Bhubaneswar", "Patna", "Guwahati"],
        "West": ["Mumbai", "Pune", "Ahmedabad", "Surat"],
    }
    regions = ["North", "South", "East", "West"]
    region_probs = [0.24, 0.30, 0.16, 0.30]
    segments = ["Consumer", "Corporate", "Home Office"]
    segment_probs = [0.50, 0.32, 0.18]

    rows = []
    for idx in range(1001, 1121):
        reg = str(rng.choice(regions, p=region_probs))
        city = str(rng.choice(region_cities[reg]))
        seg = str(rng.choice(segments, p=segment_probs))
        name = f"{first_names[(idx - 1001) % len(first_names)]} {last_names[((idx - 1001) // 3) % len(last_names)]}"
        rows.append(
            {
                "customer_id": idx,
                "customer_name": name,
                "region": reg,
                "city": city,
                "segment": seg,
            }
        )
    df = pd.DataFrame(rows)

    # Inject missing city (3 rows)
    df.loc[[5, 29, 77], "city"] = np.nan

    # Inject inconsistent casing/whitespace (3 rows)
    df.loc[12, "region"] = " north "
    df.loc[44, "region"] = "WEST"
    df.loc[88, "segment"] = "corporate "

    # Inject 3 duplicate rows
    df = pd.concat([df, df.iloc[[3, 40, 95]]], ignore_index=True)
    return df


def build_sales(
    products: pd.DataFrame, customers: pd.DataFrame, rng: np.random.Generator, n_orders: int = 2000
) -> pd.DataFrame:
    """Create n_orders sales transactions across Jan-Dec 2025 with injected quality issues."""
    # Deduplicate clean lookup for generating valid baseline orders
    prod_clean = products.drop_duplicates(subset=["product_id"]).copy()
    prod_clean["unit_cost"] = prod_clean["unit_cost"].abs()
    prod_clean["category_clean"] = prod_clean["category"].str.strip().str.title()

    cust_clean = customers.drop_duplicates(subset=["customer_id"]).copy()

    # Seasonal monthly weights (Q4 festive/year-end peak)
    month_weights = np.array([0.065, 0.062, 0.075, 0.072, 0.078, 0.082, 0.079, 0.083, 0.088, 0.095, 0.112, 0.109])
    month_weights = month_weights / month_weights.sum()

    prod_ids = prod_clean["product_id"].to_numpy()
    cust_ids = cust_clean["customer_id"].to_numpy()
    prod_lookup = prod_clean.set_index("product_id").to_dict("index")

    discount_choices = [0.0, 0.05, 0.10, 0.15, 0.20, 0.30]
    discount_probs = [0.35, 0.18, 0.20, 0.12, 0.09, 0.06]
    return_reasons = ["Defective", "Late Delivery", "Wrong Item", "Customer Changed Mind"]

    rows = []
    for i in range(n_orders):
        sale_id = 10001 + i
        month = int(rng.choice(np.arange(1, 13), p=month_weights))
        max_day = 28 if month == 2 else (30 if month in {4, 6, 9, 11} else 31)
        day = int(rng.integers(1, max_day + 1))
        order_date = f"2025-{month:02d}-{day:02d}"

        pid = int(rng.choice(prod_ids))
        cid = int(rng.choice(cust_ids))
        qty = int(rng.integers(1, 6))
        unit_price = float(prod_lookup[pid]["list_price"])
        cat_clean = prod_lookup[pid]["category_clean"]

        disc = float(rng.choice(discount_choices, p=discount_probs))
        total_amount = round(qty * unit_price * (1.0 - disc), 2)

        # Problem area: High discounts (>= 20%) and Furniture/Electronics carry higher return rates
        base_ret = 0.03
        if disc >= 0.20:
            base_ret += 0.16
        elif disc >= 0.15:
            base_ret += 0.05
        if cat_clean == "Furniture":
            base_ret += 0.04
        elif cat_clean == "Electronics":
            base_ret += 0.03

        is_ret = int(rng.random() < base_ret)
        reason = str(rng.choice(return_reasons)) if is_ret == 1 else ""

        rows.append(
            {
                "sale_id": sale_id,
                "order_date": order_date,
                "product_id": pid,
                "customer_id": cid,
                "quantity": qty,
                "unit_price": unit_price,
                "discount_pct": disc,
                "total_amount": total_amount,
                "is_returned": is_ret,
                "return_reason": reason,
            }
        )

    df = pd.DataFrame(rows)

    def valid_idx(indices: list[int]) -> list[int]:
        return [i for i in indices if i < len(df)]

    # 1. Missing order_date (12 rows) & inconsistent DD/MM/YYYY date format (10 rows)
    missing_date_idx = valid_idx([15, 110, 245, 412, 590, 733, 910, 1120, 1345, 1520, 1740, 1905])
    if missing_date_idx:
        df.loc[missing_date_idx, "order_date"] = np.nan

    slash_date_idx = valid_idx([25, 140, 310, 480, 650, 820, 1040, 1260, 1490, 1810])
    for idx in slash_date_idx:
        parts = str(df.loc[idx, "order_date"]).split("-")
        if len(parts) == 3:
            df.loc[idx, "order_date"] = f"{parts[2]}/{parts[1]}/{parts[0]}"

    # 2. Missing discount_pct (10 rows)
    missing_disc_idx = valid_idx([40, 185, 355, 525, 705, 885, 1065, 1285, 1565, 1845])
    if missing_disc_idx:
        df.loc[missing_disc_idx, "discount_pct"] = np.nan

    # 3. Invalid quantity <= 0 (8 rows: 5 negative, 3 zero)
    neg_qty_idx = valid_idx([55, 220, 460, 890, 1320])
    if neg_qty_idx:
        df.loc[neg_qty_idx, "quantity"] = -df.loc[neg_qty_idx, "quantity"]
    zero_qty_idx = valid_idx([610, 1150, 1680])
    if zero_qty_idx:
        df.loc[zero_qty_idx, "quantity"] = 0

    # 4. Invalid unit_price <= 0 (6 rows: 4 negative, 2 zero)
    neg_price_idx = valid_idx([75, 390, 940, 1420])
    if neg_price_idx:
        df.loc[neg_price_idx, "unit_price"] = -df.loc[neg_price_idx, "unit_price"]
    zero_price_idx = valid_idx([710, 1590])
    if zero_price_idx:
        df.loc[zero_price_idx, "unit_price"] = 0.0

    # 5. Out-of-range discount_pct (8 rows: 4 negative, 4 > 0.80 e.g. percentage entered as 15 instead of 0.15)
    neg_disc_idx = valid_idx([95, 430, 1020, 1610])
    if neg_disc_idx:
        df.loc[neg_disc_idx, "discount_pct"] = -0.10
    high_disc_idx = valid_idx([160, 570, 1180, 1770])
    if high_disc_idx:
        df.loc[high_disc_idx, "discount_pct"] = 1.50

    # 6. Missing or mismatched total_amount (6 missing, 6 stale/mismatched)
    na_amt_idx = valid_idx([125, 510, 980, 1390, 1640, 1950])
    if na_amt_idx:
        df.loc[na_amt_idx, "total_amount"] = np.nan
    bad_amt_idx = valid_idx([205, 675, 1105, 1475, 1715, 1985])
    if bad_amt_idx:
        df.loc[bad_amt_idx, "total_amount"] = 9999.99

    # 7. Inconsistent return_reason text on returned items (first 5 returned rows)
    ret_indices = df.index[df["is_returned"] == 1].tolist()[:5]
    for i, idx in enumerate(ret_indices):
        val = str(df.loc[idx, "return_reason"])
        df.loc[idx, "return_reason"] = f"  {val.lower()} " if i % 2 == 0 else val.upper()

    # 8. Inject duplicate sales rows
    dup_indices = valid_idx(list(range(10, 151, 10)))
    if dup_indices:
        df = pd.concat([df, df.iloc[dup_indices]], ignore_index=True)
    return df


def generate_dataset(seed: int = SEED, n_orders: int = 2000, write_files: bool = True) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Generate raw products, customers, and sales DataFrames for any seed and order count."""
    random.seed(seed)
    rng = np.random.default_rng(seed)

    products_df = build_products(rng)
    customers_df = build_customers(rng)
    sales_df = build_sales(products_df, customers_df, rng, n_orders=n_orders)

    if write_files:
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        products_df.to_csv(RAW_DIR / "products.csv", index=False)
        customers_df.to_csv(RAW_DIR / "customers.csv", index=False)
        sales_df.to_csv(RAW_DIR / "sales.csv", index=False)

    return products_df, customers_df, sales_df


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic retail sales CSVs into data/raw/.")
    parser.add_argument("--seed", type=int, default=SEED, help="Random seed (default: 42)")
    parser.add_argument("--orders", type=int, default=2000, help="Number of unique sales orders (default: 2000)")
    args = parser.parse_args()

    products_df, customers_df, sales_df = generate_dataset(seed=args.seed, n_orders=args.orders, write_files=True)

    print(f"Generated raw datasets in {RAW_DIR} with seed={args.seed}, n_orders={args.orders}:")
    print(f"  products.csv : {len(products_df)} rows")
    print(f"  customers.csv: {len(customers_df)} rows")
    print(f"  sales.csv    : {len(sales_df)} rows")


if __name__ == "__main__":
    main()
