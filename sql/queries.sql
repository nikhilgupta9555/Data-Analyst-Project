-- Analytical SQL Queries for Sales Performance Dashboard (SQLite 3 dialect)
-- Each query is preceded by "-- QUERY: <output_name>" so src/03_load_sql.py exports each result to CSV.
-- Oracle SQL migration differences are marked inline with [ORACLE].

-- QUERY: q1_overall_kpis
-- Q1: What are overall Gross Sales, Net Sales (excluding returns), Orders, AOV, and Return Rate?
SELECT
    COUNT(*) AS total_orders,
    SUM(quantity) AS total_units_sold,
    ROUND(SUM(total_amount), 2) AS gross_sales,
    ROUND(SUM(CASE WHEN is_returned = 0 THEN total_amount ELSE 0 END), 2) AS net_sales,
    ROUND(SUM(CASE WHEN is_returned = 1 THEN total_amount ELSE 0 END), 2) AS returned_sales,
    ROUND(AVG(total_amount), 2) AS avg_order_value,
    SUM(is_returned) AS returned_orders,
    ROUND(100.0 * SUM(is_returned) / COUNT(*), 2) AS return_rate_pct
FROM sales_fact;
-- [ORACLE] Replace 100.0 * ... with CAST(...) or FLOAT; syntax above works identically in Oracle 12c+.

-- QUERY: q2_monthly_mom_growth
-- Q2: How do monthly revenue and Month-over-Month (MoM) growth trend across the 12 months? (Uses JOIN, GROUP BY, LAG window function)
WITH monthly_sales AS (
    SELECT
        d.year,
        d.month,
        d.month_name,
        SUBSTR(d.date_id, 1, 7) AS year_month,
        COUNT(f.sale_id) AS orders,
        ROUND(SUM(f.total_amount), 2) AS monthly_revenue,
        ROUND(SUM(CASE WHEN f.is_returned = 0 THEN f.total_amount ELSE 0 END), 2) AS monthly_net_revenue
    FROM sales_fact f
    JOIN dim_date d ON f.date_id = d.date_id
    GROUP BY d.year, d.month, d.month_name, SUBSTR(d.date_id, 1, 7)
)
SELECT
    year_month,
    month_name,
    orders,
    monthly_revenue,
    monthly_net_revenue,
    LAG(monthly_revenue) OVER (ORDER BY year, month) AS prev_month_revenue,
    ROUND(monthly_revenue - LAG(monthly_revenue) OVER (ORDER BY year, month), 2) AS mom_diff,
    ROUND(
        100.0 * (monthly_revenue - LAG(monthly_revenue) OVER (ORDER BY year, month))
        / NULLIF(LAG(monthly_revenue) OVER (ORDER BY year, month), 0),
        2
    ) AS mom_growth_pct
FROM monthly_sales
ORDER BY year, month;
-- [ORACLE] Replace SUBSTR(d.date_id, 1, 7) with TO_CHAR(d.date_id, 'YYYY-MM') when date_id is an Oracle DATE column.

-- QUERY: q3_region_segment_performance
-- Q3: Which regions and customer segments contribute the highest sales and AOV? (Uses JOIN, GROUP BY)
SELECT
    c.region,
    c.segment,
    COUNT(f.sale_id) AS orders,
    SUM(f.quantity) AS units_sold,
    ROUND(SUM(f.total_amount), 2) AS gross_sales,
    ROUND(AVG(f.total_amount), 2) AS avg_order_value,
    ROUND(100.0 * SUM(f.is_returned) / COUNT(f.sale_id), 2) AS return_rate_pct
FROM sales_fact f
JOIN dim_customer c ON f.customer_id = c.customer_id
GROUP BY c.region, c.segment
ORDER BY gross_sales DESC;

-- QUERY: q4_category_profitability
-- Q4: Which product categories drive revenue, gross profit, and margin? (Uses JOIN, GROUP BY, CASE)
SELECT
    p.category,
    COUNT(f.sale_id) AS orders,
    SUM(f.quantity) AS units_sold,
    ROUND(SUM(f.total_amount), 2) AS gross_sales,
    ROUND(SUM(f.quantity * p.unit_cost), 2) AS total_cost,
    ROUND(SUM(f.total_amount) - SUM(f.quantity * p.unit_cost), 2) AS gross_profit,
    ROUND(
        100.0 * (SUM(f.total_amount) - SUM(f.quantity * p.unit_cost)) / NULLIF(SUM(f.total_amount), 0),
        2
    ) AS profit_margin_pct,
    ROUND(100.0 * SUM(f.is_returned) / COUNT(f.sale_id), 2) AS return_rate_pct
FROM sales_fact f
JOIN dim_product p ON f.product_id = p.product_id
GROUP BY p.category
ORDER BY gross_sales DESC;

-- QUERY: q5_top10_products
-- Q5: What are the Top-10 products by gross sales? (Uses JOIN, GROUP BY, LIMIT)
SELECT
    p.product_id,
    p.product_name,
    p.category,
    p.brand,
    COUNT(f.sale_id) AS orders,
    SUM(f.quantity) AS units_sold,
    ROUND(SUM(f.total_amount), 2) AS gross_sales,
    ROUND(100.0 * SUM(f.is_returned) / COUNT(f.sale_id), 2) AS return_rate_pct
FROM sales_fact f
JOIN dim_product p ON f.product_id = p.product_id
GROUP BY p.product_id, p.product_name, p.category, p.brand
ORDER BY gross_sales DESC
LIMIT 10;
-- [ORACLE] Replace LIMIT 10 with FETCH FIRST 10 ROWS ONLY (Oracle 12c+).

-- QUERY: q6_discount_tier_returns
-- Q6: Problem Area - How do discount tiers affect order volume, revenue leakage, and return rates? (Uses CASE, GROUP BY)
SELECT
    CASE
        WHEN discount_pct = 0 THEN 'No Discount (0%)'
        WHEN discount_pct <= 0.10 THEN 'Low Discount (1-10%)'
        WHEN discount_pct <= 0.15 THEN 'Medium Discount (15%)'
        ELSE 'High Discount (20%+)'
    END AS discount_tier,
    COUNT(*) AS orders,
    SUM(is_returned) AS returned_orders,
    ROUND(100.0 * SUM(is_returned) / COUNT(*), 2) AS return_rate_pct,
    ROUND(SUM(total_amount), 2) AS gross_sales,
    ROUND(SUM(CASE WHEN is_returned = 1 THEN total_amount ELSE 0 END), 2) AS lost_revenue_returns
FROM sales_fact
GROUP BY
    CASE
        WHEN discount_pct = 0 THEN 'No Discount (0%)'
        WHEN discount_pct <= 0.10 THEN 'Low Discount (1-10%)'
        WHEN discount_pct <= 0.15 THEN 'Medium Discount (15%)'
        ELSE 'High Discount (20%+)'
    END
ORDER BY return_rate_pct DESC;
-- [ORACLE] Identical syntax in Oracle SQL.

-- QUERY: q7_return_reasons_breakdown
-- Q7: Problem Area - Which return reasons and categories account for the most returned revenue? (Uses JOIN, GROUP BY, CASE)
SELECT
    p.category,
    COALESCE(NULLIF(f.return_reason, ''), 'Unspecified') AS return_reason,
    COUNT(*) AS returned_orders,
    ROUND(SUM(f.total_amount), 2) AS returned_revenue
FROM sales_fact f
JOIN dim_product p ON f.product_id = p.product_id
WHERE f.is_returned = 1
GROUP BY p.category, COALESCE(NULLIF(f.return_reason, ''), 'Unspecified')
ORDER BY returned_revenue DESC;
-- [ORACLE] In Oracle SQL, empty strings '' are treated as NULL, so NVL(f.return_reason, 'Unspecified') suffices.
