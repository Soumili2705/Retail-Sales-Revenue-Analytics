# Retail Sales & Revenue Analytics

A SQL project built with SQLite and Python to validate retail transactions, check data quality, and analyze sales across categories, months, and customer age groups.

## What this project does

- Defines the `retail_sales` table with primary key, `NOT NULL`, and `CHECK` constraints (`01_schema.sql`).
- Checks for duplicate transaction IDs, missing values, and calculation mismatches (`02_quality_checks.sql`).
- Analyzes overall KPIs, product categories, monthly sales, customer age groups, gender splits, large orders, and revenue vs. order share (`03_sales_analysis.sql`).
- Uses a Python script (`run_project.py`) to load the CSV into SQLite, run all 13 queries, verify totals, export CSV outputs, and build an interactive HTML dashboard (`output/dashboard.html`).

## Tools used

- **SQL (SQLite):** `CREATE TABLE`, `CHECK`, `WHERE`, `GROUP BY`, `HAVING`, `CASE`, `ROUND`, `COUNT`, `SUM`, `AVG`, `SUBSTR`, `NULLIF`, and subqueries
- **Python 3:** standard library only (`csv`, `sqlite3`, `argparse`, `pathlib`, `json`, `html`)
- **HTML / CSS / JS:** local offline dashboard generated in `output/dashboard.html`

## Main results (1,000 transactions)

Tested on `data/retail_sales_dataset.csv` (`2023-01-01` to `2024-01-01`):

- **Data quality (`Q02`–`Q04`):** 0 duplicate IDs, 0 missing or blank fields, and 0 arithmetic mismatches.
- **Overall KPIs (`Q05`):** 1,000 transactions, 1,000 customers, 2,514 units sold, 456,000 total sales, and 456.00 average purchase value.
- **Large orders (`Q10`):** 202 orders with a total amount of 1,000 or more.

| Category | Orders | Order Share | Total Sales | Revenue Share | Avg Purchase |
| --- | ---: | ---: | ---: | ---: | ---: |
| Electronics | 342 | 34.20% | 156,905 | 34.41% | 458.79 |
| Clothing | 351 | 35.10% | 155,580 | 34.12% | 443.25 |
| Beauty | 307 | 30.70% | 143,515 | 31.47% | 467.48 |

Key observations:
- Electronics brought in the highest revenue (156,905).
- Clothing had the most orders (351).
- Beauty had the highest average purchase value (467.48).
- Customers aged 40-54 (146,330) and 25-39 (144,830) made up 63.85% of total sales (`Q08`).
- Monthly sales peaked in 2023-05 at 53,150 (`Q07`).

![Sales summary preview](assets/dashboard_summary.svg)

## Files

- `01_schema.sql` — table schema and validation rules
- `02_quality_checks.sql` — data quality checks (`Q01`–`Q04`)
- `03_sales_analysis.sql` — sales and revenue share queries (`Q05`–`Q13`)
- `run_project.py` — runs all SQLite queries, reconciles totals, and creates `output/dashboard.html`
- `data/retail_sales_dataset.csv` — full 1,000-row dataset
- `data/sample_retail_sales.csv` — 13-row sample for quick testing
- `TEST_RESULTS.md` — test summary and notes

## How to run

Run on the full 1,000-row dataset:

```bash
python3 run_project.py
```

Or run on the 13-row sample:

```bash
python3 run_project.py --sample
```

Then open `output/dashboard.html` in a browser. Query CSV files are saved in `output/` (ignored by Git).

## Notes & credits

- Tested on SQLite (`Q01`–`Q13` passed); not executed on a PostgreSQL server.
- Author: Soumili Banerjee ([MIT License](LICENSE)).
- Dataset: [Retail Sales Dataset](https://www.kaggle.com/datasets/mohammadtalib786/retail-sales-dataset) by Mohammad Talib on Kaggle (CC0 – Public Domain, fictional data with unspecified currency; see [data/README.md](data/README.md)).
