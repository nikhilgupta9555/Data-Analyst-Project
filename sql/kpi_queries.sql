-- KPI Queries for Sales Performance Dashboard

-- Total Sales (overall)
CREATE OR REPLACE VIEW vw_total_sales AS
SELECT SUM(total_amount) AS total_sales
FROM sales_fact;

-- Month‑over‑Month Growth (compare current month to previous month)
CREATE OR REPLACE VIEW vw_mom_growth AS
WITH monthly AS (
    SELECT TRUNC(date_id, 'MM') AS month_start,
           SUM(total_amount) AS month_sales
    FROM sales_fact
    GROUP BY TRUNC(date_id, 'MM')
)
SELECT a.month_start,
       a.month_sales,
       a.month_sales - NVL(b.month_sales, 0) AS sales_diff,
       CASE WHEN NVL(b.month_sales, 0) = 0 THEN NULL
            ELSE (a.month_sales - b.month_sales) / b.month_sales * 100 END AS mom_pct
FROM monthly a
LEFT JOIN monthly b
  ON a.month_start = ADD_MONTHS(b.month_start, 1)
ORDER BY a.month_start DESC;

-- Top‑10 Products by Sales
CREATE OR REPLACE VIEW vw_top10_products AS
SELECT p.product_id,
       p.product_name,
       SUM(f.total_amount) AS product_sales
FROM sales_fact f
JOIN dim_product p ON f.product_id = p.product_id
GROUP BY p.product_id, p.product_name
ORDER BY product_sales DESC
FETCH FIRST 10 ROWS ONLY;

-- Regional Breakdown (sales per region)
CREATE OR REPLACE VIEW vw_sales_by_region AS
SELECT c.region,
       SUM(f.total_amount) AS region_sales
FROM sales_fact f
JOIN dim_customer c ON f.customer_id = c.customer_id
GROUP BY c.region
ORDER BY region_sales DESC;

-- Average Order Value (AOV)
CREATE OR REPLACE VIEW vw_average_order_value AS
SELECT AVG(total_amount) AS avg_order_value
FROM sales_fact;
