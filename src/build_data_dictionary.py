#!/usr/bin/env python
"""Create docs/Data_Dictionary.xlsx from cleaned CSV schemas and sample rows."""

from __future__ import annotations

from pathlib import Path
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
DOCS_DIR = PROJECT_ROOT / "docs"

DICTIONARY_ROWS = [
    ("products.csv / dim_product", "product_id", "INTEGER (PK)", "Unique identifier for each product SKU.", "101..135; NOT NULL, UNIQUE"),
    ("products.csv / dim_product", "product_name", "TEXT", "Display name of the retail product.", "ProBook 14 Laptop; trimmed"),
    ("products.csv / dim_product", "category", "TEXT", "Top-level product category.", "Electronics | Furniture | Office Supplies | Accessories"),
    ("products.csv / dim_product", "subcategory", "TEXT", "Detailed product sub-classification.", "Laptops, Chairs, Paper, Cables"),
    ("products.csv / dim_product", "brand", "TEXT", "Manufacturer or brand label.", "ApexTech, NovaHome, WorkSmart, ByteGear, EcoCraft"),
    ("products.csv / dim_product", "unit_cost", "REAL (NUMBER 10,2)", "Unit wholesale/manufacturing cost in USD/currency units.", "520.15; must be > 0"),
    ("products.csv / dim_product", "list_price", "REAL (NUMBER 10,2)", "Catalog retail price before order discounts.", "749.15; must be > 0"),
    ("customers.csv / dim_customer", "customer_id", "INTEGER (PK)", "Unique identifier for each customer.", "1001..1120; NOT NULL, UNIQUE"),
    ("customers.csv / dim_customer", "customer_name", "TEXT", "Full name of the customer or buyer.", "Aarav Sharma; trimmed"),
    ("customers.csv / dim_customer", "region", "TEXT", "Sales territory region.", "North | South | East | West"),
    ("customers.csv / dim_customer", "city", "TEXT", "Customer city (imputed by regional mode if missing).", "Mumbai, Bengaluru, Delhi, Kolkata"),
    ("customers.csv / dim_customer", "segment", "TEXT", "Customer purchasing segment.", "Consumer | Corporate | Home Office"),
    ("sales.csv / sales_fact", "sale_id", "INTEGER (PK)", "Unique transaction identifier.", "10001..12000; NOT NULL, UNIQUE"),
    ("sales.csv / sales_fact", "order_date (date_id)", "TEXT (ISO Date, FK)", "Order transaction date normalized to YYYY-MM-DD.", "2025-11-18; references dim_date(date_id)"),
    ("sales.csv / sales_fact", "product_id", "INTEGER (FK)", "Foreign key referencing dim_product(product_id).", "101..135; must exist in dim_product"),
    ("sales.csv / sales_fact", "customer_id", "INTEGER (FK)", "Foreign key referencing dim_customer(customer_id).", "1001..1120; must exist in dim_customer"),
    ("sales.csv / sales_fact", "quantity", "INTEGER", "Number of units sold in the line item.", "1..5; must be > 0"),
    ("sales.csv / sales_fact", "unit_price", "REAL (NUMBER 10,2)", "Unit selling price applied on the transaction.", "249.00; must be > 0"),
    ("sales.csv / sales_fact", "discount_pct", "REAL (NUMBER 5,2)", "Fractional discount applied (0.00 to 0.80).", "0.15 = 15% off; CHECK 0 <= discount_pct <= 0.80"),
    ("sales.csv / sales_fact", "total_amount", "REAL (NUMBER 12,2)", "Net line revenue: quantity * unit_price * (1 - discount_pct).", "636.78; must be >= 0"),
    ("sales.csv / sales_fact", "is_returned", "INTEGER (0/1 Flag)", "Flag indicating whether the order was returned.", "0 = Kept, 1 = Returned; IN (0, 1)"),
    ("sales.csv / sales_fact", "return_reason", "TEXT", "Normalized reason when is_returned = 1, else empty.", "Defective | Late Delivery | Wrong Item | Customer Changed Mind"),
    ("dim_date (Warehouse)", "date_id", "TEXT (PK / DATE)", "Calendar date primary key in YYYY-MM-DD format.", "2025-01-01..2025-12-31"),
    ("dim_date (Warehouse)", "year / quarter / month", "INTEGER", "Calendar year, quarter (1-4), and month (1-12).", "2025, 4, 11"),
    ("dim_date (Warehouse)", "month_name / day / week_of_year", "TEXT / INTEGER", "Month label and ISO calendar breakdown.", "November, 18, 47"),
]


def main() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()

    # Sheet 1: Data Dictionary
    ws = wb.active
    ws.title = "Data_Dictionary"

    headers = ["table", "column", "type", "description", "example/rule"]
    ws.append(headers)
    for row in DICTIONARY_ROWS:
        ws.append(list(row))

    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    thin_border = Border(
        left=Side(style="thin", color="D9D9D9"),
        right=Side(style="thin", color="D9D9D9"),
        top=Side(style="thin", color="D9D9D9"),
        bottom=Side(style="thin", color="D9D9D9"),
    )

    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="left", vertical="center")

    alt_fill = PatternFill(start_color="F5F8FC", end_color="F5F8FC", fill_type="solid")
    for row_idx in range(2, ws.max_row + 1):
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.border = thin_border
            cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            if row_idx % 2 == 0:
                cell.fill = alt_fill

    col_widths = [26, 26, 20, 48, 48]
    for i, width in enumerate(col_widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.freeze_panes = "A2"

    # Sheet 2: Sample Rows (5 rows per cleaned table)
    ws_samples = wb.create_sheet("Sample_Rows")
    row_cursor = 1
    for fname in ["products.csv", "customers.csv", "sales.csv"]:
        fpath = CLEAN_DIR / fname
        if not fpath.exists():
            continue
        df_sample = pd.read_csv(fpath).head(5)
        title_cell = ws_samples.cell(row=row_cursor, column=1, value=f"Sample: {fname} (first 5 cleaned rows)")
        title_cell.font = Font(bold=True, size=11, color="1F4E78")
        row_cursor += 1
        for c_idx, col_name in enumerate(df_sample.columns, start=1):
            hc = ws_samples.cell(row=row_cursor, column=c_idx, value=col_name)
            hc.fill = header_fill
            hc.font = header_font
        row_cursor += 1
        for _, rec in df_sample.iterrows():
            for c_idx, val in enumerate(rec.tolist(), start=1):
                ws_samples.cell(row=row_cursor, column=c_idx, value="" if pd.isna(val) else val)
            row_cursor += 1
        row_cursor += 1

    for col in ws_samples.columns:
        max_len = max((len(str(c.value or "")) for c in col), default=12)
        ws_samples.column_dimensions[get_column_letter(col[0].column)].width = min(max(max_len + 3, 14), 32)

    out_path = DOCS_DIR / "Data_Dictionary.xlsx"
    wb.save(out_path)
    print(f"Saved Excel data dictionary to {out_path}")


if __name__ == "__main__":
    main()
