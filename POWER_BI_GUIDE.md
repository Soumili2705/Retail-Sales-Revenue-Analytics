# Power BI Guide (Web & Desktop)

Build the interactive report in **Power BI Web (`app.powerbi.com`)** on macOS (or Power BI Desktop on Windows) using the SQL-validated CSV outputs.

## Option A: Power BI Web (`app.powerbi.com`, recommended on Mac)

1. Generate the Power BI-ready dataset locally:
   ```bash
   python3 run_project.py
   ```
   This writes `output/retail_sales_powerbi.csv` (9 base columns plus pre-computed `sales_month`, `age_group`, and `transaction_tier` matching `03_sales_analysis.sql`) and `output/retail_sales_clean.csv` (9 base columns only).

2. Open [app.powerbi.com](https://app.powerbi.com) and sign in. Open your target workspace (a standard workspace if available, or **My workspace**; tenant/workspace settings control whether web semantic-model editing and `.pbix` downloads are enabled).

3. Upload the CSV to create a semantic model:
   - Select **+ New item** > **Semantic model** > **CSV** (or **Excel or CSV**), then upload `output/retail_sales_powerbi.csv`.
   - In the data preview, verify column types: `sale_date` as **Date**; `transaction_id`, `age`, and `quantity` as **Whole Number**; `unit_price` and `total_amount` as **Decimal / Number**; and text columns (`customer_id`, `gender`, `product_category`, `sales_month`, `age_group`, `transaction_tier`) as **Text**.
   - Choose **Create a report** (or **Create a semantic model only** first if you plan to edit DAX measures online).

4. Add KPI calculations (choose one approach depending on your workspace permissions):
   - **If web semantic-model editing is enabled:** Open your semantic model > **Open semantic model** (Editing mode) and add these DAX measures (replace `'retail_sales_powerbi'` with your table name if different):
     ```dax
     Total Sales = SUM('retail_sales_powerbi'[total_amount])
     ```
     ```dax
     Transactions = DISTINCTCOUNT('retail_sales_powerbi'[transaction_id])
     ```
     ```dax
     Units Sold = SUM('retail_sales_powerbi'[quantity])
     ```
     ```dax
     Average Transaction = DIVIDE([Total Sales], [Transactions])
     ```
   - **No-DAX fallback (works directly in the web report editor):** Drag the raw columns into visual field wells and set their aggregation dropdowns:
     - Total Sales: `total_amount` (**Sum**)
     - Transactions: `transaction_id` (**Count (Distinct)**)
     - Units Sold: `quantity` (**Sum**)
     - Average Transaction: `total_amount` (**Average**)

5. Build the report visuals:
   - **4 Card visuals:** Transactions (`1,000`), Units Sold (`2,514`), Total Sales (`456,000`), Average Transaction (`456.00`).
   - **Clustered bar chart (Category):** `product_category` on Y-axis, Total Sales on X-axis.
   - **Line chart (Monthly trend):** `sales_month` on X-axis (sorted ascending so `2023-01` through `2024-01` appear chronologically), Total Sales on Y-axis.
   - **Clustered bar chart (Age groups):** `age_group` on Y-axis, Total Sales on X-axis.
   - **Slicers:** Add slicers for `product_category`, `gender`, and `age_group` (and optionally `transaction_tier`).
   - Avoid currency symbols because the source dataset does not specify currency.

6. Reconcile your Power BI visuals against the SQL CSV outputs (full 1,000-row dataset):
   - Overall KPIs (`output/q05.csv`): `1,000` transactions, `2,514` units sold, `456,000` total sales, `456.00` average transaction value.
   - Category totals (`output/q06.csv`): Electronics `156,905`, Clothing `155,580`, Beauty `143,515`.
   - Monthly totals (`output/q07.csv`): 13 months from `2023-01` (`35,450`) to `2024-01` (`1,530`), peaking in `2023-05` (`53,150`).
   - Age-group totals (`output/q08.csv`): `40-54` (`146,330`), `25-39` (`144,830`), `55+` (`90,190`), `Under 25` (`74,650`).

7. Save & export for GitHub:
   - Click **File > Save** in Power BI Web.
   - Save report screenshots (or **File > Export > PDF**) into your repository (for example, `powerbi/`) before pushing to GitHub.
   - If your workspace allows **File > Download this file** to export a `.pbix` copy, confirm the Kaggle dataset's CC0 licensing terms before committing a `.pbix` file that embeds the full 1,000 rows.

## Option B: Power BI Desktop (Windows)

1. Choose **Home > Get data > Text/CSV** and select `output/retail_sales_powerbi.csv` (or `output/retail_sales_clean.csv`).
2. Choose **Transform Data** if needed to verify column types (`sale_date` as Date, `transaction_id` and `quantity` as Whole Number, `unit_price` and `total_amount` as Decimal Number), then click **Close & Apply** and rename the table to `RetailSales`.
3. Create the four DAX measures (`SUM(RetailSales[total_amount])`, `DISTINCTCOUNT(RetailSales[transaction_id])`, `SUM(RetailSales[quantity])`, `DIVIDE([Total Sales], [Transactions])`), build the visuals above, and save as `retail-sales-dashboard.pbix`.

## Interview notes

- `GROUP BY` combines records with matching categories; `SUM` adds their amounts.
- `WHERE` filters individual records before grouping; `HAVING` filters groups after aggregation.
- `CASE` creates age bands (`Under 25`, `25-39`, `40-54`, `55+`) and transaction tiers (`Large (>= 1000)` vs `Standard (< 1000)`) from numeric values.
- Average transaction value equals total sales divided by transaction count.
- The dataset has sales amounts but no costs, so profit cannot be calculated. The dataset is fictional, not company financial data.
