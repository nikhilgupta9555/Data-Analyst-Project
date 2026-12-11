-- Star Schema for Sales Performance Dashboard
-- Primary dialect: SQLite 3 (executed by src/03_load_sql.py)
-- Oracle migration differences are marked inline with [ORACLE].

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS sales_fact;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_date;

-- Dimension: Product
-- [ORACLE] Replace INTEGER with NUMBER(10), TEXT with VARCHAR2(100/200), REAL with NUMBER(10,2).
CREATE TABLE dim_product (
    product_id   INTEGER PRIMARY KEY,
    product_name TEXT    NOT NULL,
    category     TEXT    NOT NULL CHECK (category IN ('Electronics', 'Furniture', 'Office Supplies', 'Accessories')),
    subcategory  TEXT    NOT NULL,
    brand        TEXT    NOT NULL,
    unit_cost    REAL    NOT NULL CHECK (unit_cost > 0),
    list_price   REAL    NOT NULL CHECK (list_price > 0)
);

-- Dimension: Customer
-- [ORACLE] Replace INTEGER with NUMBER(10), TEXT with VARCHAR2(100/200).
CREATE TABLE dim_customer (
    customer_id   INTEGER PRIMARY KEY,
    customer_name TEXT    NOT NULL,
    region        TEXT    NOT NULL CHECK (region IN ('North', 'South', 'East', 'West')),
    city          TEXT    NOT NULL,
    segment       TEXT    NOT NULL CHECK (segment IN ('Consumer', 'Corporate', 'Home Office'))
);

-- Dimension: Date
-- [ORACLE] Use DATE for date_id, NUMBER(4)/NUMBER(2) for numeric parts, and VARCHAR2(15) for month_name.
CREATE TABLE dim_date (
    date_id      TEXT    PRIMARY KEY, -- ISO-8601 YYYY-MM-DD
    year         INTEGER NOT NULL CHECK (year >= 2020),
    quarter      INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month        INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name   TEXT    NOT NULL,
    day          INTEGER NOT NULL CHECK (day BETWEEN 1 AND 31),
    week_of_year INTEGER NOT NULL CHECK (week_of_year BETWEEN 1 AND 53)
);

-- Fact Table: Sales
-- [ORACLE] Replace INTEGER with NUMBER(10)/NUMBER(1), TEXT with DATE/VARCHAR2(100), REAL with NUMBER(12,2).
CREATE TABLE sales_fact (
    sale_id       INTEGER PRIMARY KEY,
    product_id    INTEGER NOT NULL REFERENCES dim_product(product_id),
    customer_id   INTEGER NOT NULL REFERENCES dim_customer(customer_id),
    date_id       TEXT    NOT NULL REFERENCES dim_date(date_id),
    quantity      INTEGER NOT NULL CHECK (quantity > 0),
    unit_price    REAL    NOT NULL CHECK (unit_price > 0),
    discount_pct  REAL    NOT NULL CHECK (discount_pct >= 0 AND discount_pct <= 0.80),
    total_amount  REAL    NOT NULL CHECK (total_amount >= 0),
    is_returned   INTEGER NOT NULL CHECK (is_returned IN (0, 1)),
    return_reason TEXT
);

-- Indexes for analytical query performance
-- [ORACLE] Syntax for CREATE INDEX is identical in Oracle SQL.
CREATE INDEX idx_sales_product  ON sales_fact(product_id);
CREATE INDEX idx_sales_customer ON sales_fact(customer_id);
CREATE INDEX idx_sales_date     ON sales_fact(date_id);
