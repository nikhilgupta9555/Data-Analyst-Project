# Star Schema & ER Diagram Guide

## 1. Star Schema Overview
The warehouse uses a classic **1-fact, 3-dimension star schema** centered on `sales_fact`:
- **Fact Table:** `sales_fact` (grain: one row per sales transaction `sale_id`)
- **Dimension Tables:**
  - `dim_product` (`product_id` PK) — 1-to-many with `sales_fact`
  - `dim_customer` (`customer_id` PK) — 1-to-many with `sales_fact`
  - `dim_date` (`date_id` PK) — 1-to-many with `sales_fact`

## 2. Mermaid ER Diagram
```mermaid
erDiagram
    DIM_PRODUCT {
        INTEGER product_id PK
        TEXT product_name
        TEXT category
        TEXT subcategory
        TEXT brand
        REAL unit_cost
        REAL list_price
    }
    DIM_CUSTOMER {
        INTEGER customer_id PK
        TEXT customer_name
        TEXT region
        TEXT city
        TEXT segment
    }
    DIM_DATE {
        TEXT date_id PK
        INTEGER year
        INTEGER quarter
        INTEGER month
        TEXT month_name
        INTEGER day
        INTEGER week_of_year
    }
    SALES_FACT {
        INTEGER sale_id PK
        INTEGER product_id FK
        INTEGER customer_id FK
        TEXT date_id FK
        INTEGER quantity
        REAL unit_price
        REAL discount_pct
        REAL total_amount
        INTEGER is_returned
        TEXT return_reason
    }

    DIM_PRODUCT ||--o{ SALES_FACT : "sold in"
    DIM_CUSTOMER ||--o{ SALES_FACT : "places"
    DIM_DATE ||--o{ SALES_FACT : "recorded on"
```

## 3. How to Draw This ER Diagram in draw.io (diagrams.net)
1. Open **draw.io** -> Create **Blank Diagram** -> enable the **Entity Relation** shape library on the left sidebar.
2. Drag **4 Entity / Table** shapes onto the canvas:
   - Place `sales_fact` in the **center**.
   - Place `dim_product` on the **left**, `dim_customer` on the **right**, and `dim_date` at the **top** (or bottom).
3. Add attributes inside each entity box, marking **PK** at the top of each dimension and **PK + 3 FKs** (`product_id`, `customer_id`, `date_id`) in `sales_fact`.
4. Connect each dimension to `sales_fact` using **Crow's Foot** connectors:
   - `1` (one, mandatory) bar on the dimension side (`dim_product`, `dim_customer`, `dim_date`).
   - `0..N` (zero-to-many crow's foot) on the `sales_fact` side.
5. Color-code `sales_fact` in light blue/amber and the three `dim_*` tables in soft slate/green, then export as `docs/er_diagram.png` or `.svg` for your report.

## 4. Key SQLite-to-Oracle Schema Differences
| Feature | SQLite (`sql/schema.sql`) | Oracle Equivalent |
|---------|---------------------------|-------------------|
| Integer keys & counts | `INTEGER` | `NUMBER(10)` / `NUMBER(1)` |
| Variable-length strings | `TEXT` | `VARCHAR2(100)` or `VARCHAR2(200)` |
| Currency / decimal amounts | `REAL` | `NUMBER(10,2)` or `NUMBER(12,2)` |
| Date primary key | `TEXT` (`YYYY-MM-DD`) | `DATE` |
| Foreign key enforcement | Requires `PRAGMA foreign_keys = ON;` | Enabled by default |
| Drop-before-create | `DROP TABLE IF EXISTS ...;` | `DROP TABLE ... CASCADE CONSTRAINTS;` (or PL/SQL existence check) |
