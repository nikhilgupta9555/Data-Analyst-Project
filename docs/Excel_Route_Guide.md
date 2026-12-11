# Excel Route Implementation Guide (P14)

If delivering the dashboard in **Microsoft Excel** without Power BI or Streamlit, follow these steps using the raw files in `data/raw/`.

## 1. Data Cleaning with Excel Power Query
1. Open a blank Excel workbook -> **Data -> Get Data -> From File -> From Text/CSV** -> load `products.csv`, `customers.csv`, and `sales.csv` (click **Transform Data** for each).
2. **In `products` query:**
   - **Remove Duplicates:** Select `product_id` -> **Home -> Remove Rows -> Remove Duplicates**.
   - **Fix Text:** Select `category` and `brand` -> **Transform -> Format -> Trim**, then **Capitalize Each Word** (and replace `Ecocraft` with `EcoCraft`).
   - **Replace Errors / Negative Cost:** Add custom column or transform `unit_cost` with `Number.Abs([unit_cost])`.
3. **In `customers` query:**
   - **Remove Duplicates:** Select `customer_id` -> **Remove Duplicates**.
   - **Fix Text:** Select `region` and `segment` -> **Transform -> Format -> Trim -> Capitalize Each Word**.
   - **Fill Missing Cities:** Replace `null`/empty in `city` with regional modal city (e.g. `Mumbai` for `West`).
4. **In `sales` query:**
   - **Remove Duplicates:** Select `sale_id` -> **Remove Duplicates**.
   - **Standardize Dates:** Select `order_date` -> **Data Type -> Using Locale -> Date (English - United Kingdom)** to parse mixed `DD/MM/YYYY` and `YYYY-MM-DD`, then **Fill -> Down** to impute missing dates.
   - **Fix Invalid Numbers:**
     - `quantity`: Replace `0` with `1`, apply `Number.Abs`.
     - `unit_price`: Merge with `products` on `product_id` and use `list_price` wherever `unit_price <= 0`.
     - `discount_pct`: Replace `null` and `< 0` with `0`; divide values `> 0.80` by `10`.
   - **Recompute `total_amount`:** Remove old `total_amount` and **Add Column -> Custom Column**:
     `= Number.Round([quantity] * [unit_price] * (1 - [discount_pct]), 2)`
   - **Fix `return_reason`:** **Trim** -> **Capitalize Each Word**.
5. **Merge Dimension Columns into `sales` (or load to Excel Data Model):** Merge `category`, `product_name`, `unit_cost` from `products` and `region`, `segment` from `customers`, then **Close & Load To -> PivotTable Report / Table** (`CleanSales`).

---

## 2. Pivot Tables for the 5 Business Questions
Create a sheet named `Pivot_Analysis` with 5 Pivot Tables sourced from `CleanSales`:
1. **PT1 (Executive KPIs):** Values = `Sum of total_amount`, `Count of sale_id`, `Average of total_amount`, `Sum of is_returned`.
2. **PT2 (Monthly Trend & MoM):** Rows = `order_date` (Grouped by **Months**); Values = `Sum of total_amount`, and a second `Sum of total_amount` shown as **Show Values As -> % Difference From -> (previous)**.
3. **PT3 (Region & Segment):** Rows = `region`, Columns = `segment`; Values = `Sum of total_amount`, `Average of total_amount`.
4. **PT4 (Category & Top 10 Products):** Rows = `category`, `product_name` (apply **Value Filters -> Top 10**); Values = `Sum of total_amount`, `Sum of gross_profit`.
5. **PT5 (Returns & Discounts Problem Area):** Group `discount_pct` into tiers (`0%`, `1-10%`, `15%`, `20%+`) in Rows; Values = `Count of sale_id`, `Sum of is_returned`, and calculated field `Return Rate = is_returned / 1`.

---

## 3. Dashboard Sheet with Slicers
1. Create a sheet named `Dashboard` (turn off **View -> Gridlines**).
2. Add **4 KPI Cards** at the top linked directly via `=GETPIVOTDATA(...)` to `PT1`.
3. Insert **PivotCharts** from `PT2` (Line chart), `PT3` (Clustered column), `PT4` (Bar chart), and `PT5` (Combo column/line chart).
4. Select any PivotChart -> **PivotChart Analyze -> Insert Slicer** for `region`, `category`, `segment`, and **Insert Timeline** for `order_date`.
5. Right-click each Slicer -> **Report Connections** -> check all 5 PivotTables so every slicer updates the entire dashboard simultaneously.

---

## 4. Cross-Check Formulas
Place a small validation block on `Dashboard` (or `Audit`) to confirm Pivot totals match raw/cleaned table totals:
- **Gross Sales Check:** `=SUM(CleanSales[total_amount]) - GETPIVOTDATA("total_amount", Pivot_Analysis!$A$3)` (must equal `0.00`).
- **Order Count Check:** `=COUNTA(CleanSales[sale_id]) - GETPIVOTDATA("sale_id", Pivot_Analysis!$A$3)` (must equal `0`).
- **Return Rate Check:** `=AVERAGE(CleanSales[is_returned])` vs Pivot `Return Rate %` (difference `< 0.0001`).
