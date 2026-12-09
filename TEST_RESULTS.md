# Verification & Test Results

- **Execution engine:** Python 3 standard-library SQLite (`run_project.py`).

## Full Dataset (`data/retail_sales_dataset.csv` — 1,000 rows)

Executed via `python3 run_project.py`:

- **SQL execution:** All 13 queries (`Q01`–`Q13`) passed execution.
- **Coverage (`Q01`):** `1,000` records from `2023-01-01` to `2024-01-01`.
- **Quality checks (`Q02`–`Q04`):** `0` duplicate `transaction_id` rows (also enforced by `PRIMARY KEY` in `01_schema.sql`), `0` missing/blank fields, and `0` arithmetic mismatches (`ABS(total_amount - quantity * unit_price) > 0.005`).
- **Overall KPIs (`Q05`):** `1,000` transactions, `1,000` distinct customers, `2,514` units sold, `456,000` total sales, `456.00` average transaction value.
- **Revenue vs. Order Share (`Q13`):** Electronics (`34.20%` orders, `34.41%` revenue), Clothing (`35.10%` orders, `34.12%` revenue), Beauty (`30.70%` orders, `31.47%` revenue).
- **Aggregate reconciliation (`PASS`):** Category (`Q06`), monthly (`Q07`), age-group (`Q08`), category/gender (`Q11`), and share (`Q13`) totals all reconcile with `456,000` sales and `1,000` transactions.
- **Generated files:** `output/q01.csv`–`q13.csv`, `output/retail_sales_clean.csv`, `output/dashboard.html`, and `assets/dashboard_summary.svg`.

## Sample Dataset (`data/sample_retail_sales.csv` — 13 rows)

Executed via `python3 run_project.py --sample`:

- All 13 SQL queries executed successfully; quality checks and aggregate reconciliation passed.

## Scope Limitations

- SQL scripts have been verified on SQLite, not on a live PostgreSQL server.
