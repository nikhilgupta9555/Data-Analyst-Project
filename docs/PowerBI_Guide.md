# Power BI Implementation Guide (P12 & P13)

## 1. Click-by-Click Data Load & Star Schema Setup
1. Open **Power BI Desktop** -> click **Get data** -> **Text/CSV**.
2. Load the three cleaned tables from `data/clean/`:
   - `sales.csv` (rename query to `sales_fact`)
   - `products.csv` (rename query to `dim_product`)
   - `customers.csv` (rename query to `dim_customer`)
3. Verify data types in **Power Query Editor**:
   - `order_date` -> **Date**, `quantity` / IDs / `is_returned` -> **Whole Number**, `unit_price` / `unit_cost` / `list_price` / `discount_pct` / `total_amount` -> **Decimal Number**.
   - Click **Close & Apply**.
4. Create a dedicated **Date Table** (`dim_date`) via **Modeling -> New table**:
   ```dax
   dim_date =
   ADDCOLUMNS (
       CALENDAR ( DATE ( 2025, 1, 1 ), DATE ( 2025, 12, 31 ) ),
       "Year", YEAR ( [Date] ),
       "Quarter", "Q" & FORMAT ( [Date], "Q" ),
       "Month Number", MONTH ( [Date] ),
       "Month Name", FORMAT ( [Date], "MMMM" ),
       "Year-Month", FORMAT ( [Date], "YYYY-MM" )
   )
   ```
5. **Mark as Date Table:** Select `dim_date` -> **Table tools -> Mark as date table** -> choose `[Date]`.
6. Open **Model view** and configure **One-to-Many (`1:*`) Single-Direction** relationships:
   - `dim_product[product_id]` (1) -> `sales_fact[product_id]` (*)
   - `dim_customer[customer_id]` (1) -> `sales_fact[customer_id]` (*)
   - `dim_date[Date]` (1) -> `sales_fact[order_date]` (*)

---

## 2. Core DAX Measures (with One-Line Explanations)
Create a `_Measures` table (**Home -> Enter data**) and add these measures:

```dax
Gross Sales = SUM ( sales_fact[total_amount] )
```
*Calculates total revenue across all orders before deducting returns.*

```dax
Net Sales = CALCULATE ( [Gross Sales], sales_fact[is_returned] = 0 )
```
*Calculates revenue retained exclusively from non-returned orders.*

```dax
Total Orders = DISTINCTCOUNT ( sales_fact[sale_id] )
```
*Counts the unique number of sales transactions.*

```dax
Average Order Value = DIVIDE ( [Gross Sales], [Total Orders], 0 )
```
*Computes average gross revenue earned per order.*

```dax
Return Rate % = DIVIDE ( CALCULATE ( [Total Orders], sales_fact[is_returned] = 1 ), [Total Orders], 0 )
```
*Measures the percentage of total orders that resulted in a return.*

```dax
Returned Revenue = CALCULATE ( [Gross Sales], sales_fact[is_returned] = 1 )
```
*Totals the dollar value lost to returned transactions.*

```dax
Gross Profit =
SUMX (
    sales_fact,
    sales_fact[total_amount] - sales_fact[quantity] * RELATED ( dim_product[unit_cost] )
)
```
*Calculates total gross profit by subtracting product unit cost per line item.*

```dax
MoM Growth % =
VAR PrevMonth = CALCULATE ( [Gross Sales], DATEADD ( dim_date[Date], -1, MONTH ) )
RETURN DIVIDE ( [Gross Sales] - PrevMonth, PrevMonth )
```
*Compares current month Gross Sales against the previous month as a percentage change.*

---

## 3. Recommended 3-Page Report Layout
### Shared Global Slicers (Top or Left Panel, Synced Across Pages)
- `dim_date[Year-Month]` (Dropdown / Between)
- `dim_customer[region]` (Tile / Horizontal Slicer)
- `dim_product[category]` (Dropdown)
- `dim_customer[segment]` (Dropdown)

### Page 1: Overview (Executive Summary)
- **Top Row (5 KPI Cards):** `Gross Sales`, `Net Sales`, `Total Orders`, `Average Order Value`, `Return Rate %`.
- **Main Visual 1 (Line & Clustered Column Chart):** `Year-Month` on X-axis; `Gross Sales` & `Net Sales` lines + `MoM Growth %` on secondary axis.
- **Main Visual 2 (Horizontal Bar Chart):** Top 10 `dim_product[product_name]` by `Gross Sales`.
- **Main Visual 3 (Donut / Stacked Bar):** `Gross Sales` split by `dim_customer[segment]`.

### Page 2: Region & Product Performance
- **Visual 1 (Clustered Column Chart):** `Gross Sales` and `Average Order Value` by `dim_customer[region]`.
- **Visual 2 (Matrix / Table):** `category` -> `subcategory` -> `product_name` hierarchy showing `Gross Sales`, `Gross Profit`, `Return Rate %`.
- **Visual 3 (Scatter / Clustered Bar):** `Gross Profit` vs `Gross Sales` by `category`.
- **Drill-Through Page (`Product Details`):** Add `dim_product[product_name]` to **Drill-through filters** so right-clicking any product reveals its monthly trend, regional sales, and return reasons.

### Page 3: Returns & Discounts (Problem Area)
- **Visual 1 (KPI Cards):** `Returned Revenue`, `Return Rate %`, High-Discount Orders (`discount_pct >= 0.20`).
- **Visual 2 (Line & Column Chart):** Calculated `Discount Tier` column on X-axis, `Return Rate %` on columns, `Returned Revenue` on line.
- **Visual 3 (Stacked Bar Chart):** `Returned Revenue` by `sales_fact[return_reason]` and `dim_product[category]`.
- **Visual 4 (Detail Table):** Individual high-discount returned orders (`sale_id`, `product_name`, `discount_pct`, `total_amount`, `return_reason`).

### Readable Colour Palette
- **Primary Brand Navy:** `#1F4E78` (Gross Sales, primary bars)
- **Positive Accent Teal/Green:** `#2E8B57` (Net Sales, Gross Profit)
- **Neutral Slate:** `#5C6F7E` (secondary gridlines, labels)
- **Alert Coral/Crimson:** `#C0392B` (Return Rate %, Returned Revenue — used strictly for risk metrics)
- **Canvas Background:** `#F8FAFC` with white `#FFFFFF` cards and `1px #E2E8F0` borders for high contrast and accessibility.
