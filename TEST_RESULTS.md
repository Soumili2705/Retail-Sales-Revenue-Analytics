# Verification & Test Results

- **Execution engine:** Python 3 standard-library SQLite (`run_project.py`).

## Full Dataset (`data/retail_sales_dataset.csv` — 1,000 rows)

Executed via `python3 run_project.py`:

- **SQL execution:** 12 of 12 queries (`Q01`–`Q12`) executed successfully (`PASS (execution)`).
- **Date coverage (`Q01`):** `2023-01-01` to `2024-01-01` (`1,000` records).
- **Data quality checks (`Q02`–`Q04`):** `0` duplicate `transaction_id` rows (also enforced by `PRIMARY KEY` in `01_schema.sql`), `0` missing or blank fields, and `0` arithmetic mismatches (`ABS(total_amount - quantity * unit_price) > 0.005`).
- **Overall KPIs (`Q05`):** `1,000` transactions, `1,000` distinct customers, `2,514` units sold, `456,000` total sales, `456.00` average transaction value.
- **Aggregate reconciliation (`PASS`):** Category (`Q06`: Electronics `156,905`, Clothing `155,580`, Beauty `143,515`), monthly (`Q07`: 13 months), age-group (`Q08`: `40-54` `146,330`, `25-39` `144,830`, `55+` `90,190`, `Under 25` `74,650`), and category/gender (`Q11`: 6 rows) totals all sum to `456,000`.
- **Additional analysis:** `202` high-value orders with `total_amount >= 1000` (`Q10`), and all `3` product categories appear in `Q12` (`HAVING COUNT(*) >= 10`).
- **Generated artifacts (local `output/` + tracked SVG):** `output/q01.csv`–`q12.csv`, `output/retail_sales_clean.csv`, `output/retail_sales_powerbi.csv`, `output/dashboard.html`, and `assets/dashboard_summary.svg`.

## Sample Dataset (`data/sample_retail_sales.csv` — 13 rows)

Executed via `python3 run_project.py --sample`:

- All 12 queries executed successfully; quality checks and aggregate reconciliation passed.

## Scope & Environment Limitations

- **PostgreSQL:** SQL scripts follow standard ANSI/SQLite-compatible syntax, but have not been executed against a native PostgreSQL server here.
- **Power BI:** No `.pbix` file has been built or executed here; `output/retail_sales_powerbi.csv` and `POWER_BI_GUIDE.md` provide export data and setup steps for external BI tools.

## Reproduce

```bash
python3 run_project.py
```

For the 13-row quick check:

```bash
python3 run_project.py --sample
```
