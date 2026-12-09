# Retail Sales & Revenue Analytics (SQL Portfolio Project)

A SQL data validation and revenue analytics project maintained by **Soumili Banerjee**. It validates raw retail transactions against relational constraints, audits data quality, computes business KPIs across categories, months, and customer demographics using SQLite, and generates an interactive HTML dashboard plus BI-ready exports.

## Dashboard Preview

![Retail Sales Dashboard](assets/dashboard_summary.svg)

## Project objectives

- Enforce relational schema constraints (`PRIMARY KEY`, `NOT NULL`, `CHECK`) on transaction records (`01_schema.sql`).
- Audit duplicate transaction IDs, missing/blank fields, and line-item arithmetic mismatches (`02_quality_checks.sql`).
- Analyze revenue KPIs, category performance, monthly seasonality, customer age bands, gender splits, and high-value orders (`03_sales_analysis.sql`).
- Automate repeatable SQL execution, aggregate reconciliation, interactive HTML visualization, and clean CSV exports (`run_project.py`).

## Tools and skills

- **SQL:** `CREATE TABLE`, `CHECK` constraints, `SELECT`, `WHERE`, `GROUP BY`, `HAVING`, `ORDER BY`, `CASE`, `COUNT(DISTINCT)`, `SUM`, `AVG`, `ROUND`, `SUBSTR`, `ABS`.
- **Database & Automation:** SQLite (standard-library execution via Python 3, zero external packages required).
- **Visualization & BI:** Interactive HTML dashboard (`output/dashboard.html` with live Category, Gender, Age Group, Month, and Transaction Size filters) plus pre-enriched CSV exports (`output/retail_sales_powerbi.csv`) compatible with **Google Looker Studio**, **Tableau Public**, or **Power BI** (see [POWER_BI_GUIDE.md](POWER_BI_GUIDE.md)).

## Verified results (full 1,000-row dataset)

Executed locally via `python3 run_project.py` on `data/retail_sales_dataset.csv` (`2023-01-01` to `2024-01-01`):

- **Data quality checks (`Q02`–`Q04`):** `0` duplicate transaction IDs, `0` missing or blank fields, and `0` arithmetic mismatches (`ABS(total_amount - quantity * unit_price) > 0.005`).
- **Overall KPIs (`Q05`):** `1,000` transactions | `1,000` distinct customers | `2,514` units sold | `456,000` total sales | `456.00` average transaction value.
- **High-value transactions (`Q10`):** `202` orders with `total_amount >= 1000`.

### Category performance (`Q06` & `Q09`)

| Product Category | Transactions | Units Sold | Total Sales | Avg Purchase Value |
| --- | ---: | ---: | ---: | ---: |
| Electronics | 342 | 849 | 156,905 | 458.79 |
| Clothing | 351 | 894 | 155,580 | 443.25 |
| Beauty | 307 | 771 | 143,515 | 467.48 |

### Customer age group breakdown (`Q08`)

| Age Group | Transactions | Total Sales |
| --- | ---: | ---: |
| `40-54` | 342 | 146,330 |
| `25-39` | 293 | 144,830 |
| `55+` | 216 | 90,190 |
| `Under 25` | 149 | 74,650 |

### Key analytical insights

- **Category leaders:** Electronics generated the highest revenue (`156,905`), Clothing recorded the highest transaction volume (`351` orders, `894` units), and Beauty achieved the highest average order value (`467.48`).
- **Seasonality (`Q07`):** Monthly sales peaked in `2023-05` (`53,150` across `105` transactions), followed by `2023-10` (`46,580`) and `2023-12` (`44,690`), while `2023-09` was the lowest full month (`23,620`). (`2024-01` contains only `2` transactions on `2024-01-01` totaling `1,530`).
- **Demographics:** The `40-54` and `25-39` age groups together generated `291,160` of `456,000` total sales (`63.85%`).

## Dataset

Source: [Retail Sales Dataset by Mohammad Talib on Kaggle](https://www.kaggle.com/datasets/mohammadtalib786/retail-sales-dataset) (**License: CC0 – Public Domain**). The complete dataset (`data/retail_sales_dataset.csv`) contains 1,000 fictional retail transactions across nine columns (`Transaction ID`, `Date`, `Customer ID`, `Gender`, `Age`, `Product Category`, `Quantity`, `Price per Unit`, `Total Amount`). Currency is unspecified.

Both the complete 1,000-row dataset (`data/retail_sales_dataset.csv`) and a 13-record quick-test excerpt (`data/sample_retail_sales.csv`) are included in the repository so the analysis runs immediately after cloning. Generated files in `output/` remain git-ignored and are produced locally by `run_project.py`. See [dataset notes](data/README.md) for attribution details.

## How to run

Python 3 is required; no third-party packages are needed.

**Full dataset run (works immediately after cloning):**

```bash
python3 run_project.py
```

**Quick sample run (13-row subset):**

```bash
python3 run_project.py --sample
```

Open `output/dashboard.html` in any browser for the interactive dashboard (with live Category, Gender, Age Group, Month, and Transaction Size slicers and clickable cross-filtering). The runner also writes `output/q01.csv`–`q12.csv`, `output/retail_sales_clean.csv`, and `output/retail_sales_powerbi.csv` (pre-enriched with `sales_month`, `age_group`, and `transaction_tier` for external BI tools). On Windows, use `python` instead of `python3` if required.

## Project structure

| File | Purpose |
| --- | --- |
| `01_schema.sql` | Create the `retail_sales` table and validation constraints |
| `02_quality_checks.sql` | Data quality checks (`Q01`–`Q04`) |
| `03_sales_analysis.sql` | KPIs, trends, and segmentation queries (`Q05`–`Q12`) |
| `run_project.py` | Automated SQLite runner, reconciliation checks, SVG summary, and interactive HTML dashboard |
| `assets/dashboard_summary.svg` | Vector summary chart rendered in this README from verified SQLite aggregates |
| `data/` | Complete 1,000-row CC0 dataset, 13-row sample CSV, and dataset attribution |
| `POWER_BI_GUIDE.md` | Optional Power BI Web/Desktop setup and DAX measures |
| `TEST_RESULTS.md` | Full 1,000-row and 13-row sample verification results and limitations |

## Verification & environment notes

- **SQLite (1,000-row full dataset & 13-row sample):** 12 of 12 queries executed successfully; quality checks and aggregate reconciliation passed.
- **PostgreSQL:** SQL uses standard ANSI/SQLite-compatible syntax; not executed against a live PostgreSQL server.
- **BI integration:** Interactive visualization is built into `output/dashboard.html`; `output/retail_sales_powerbi.csv` and [POWER_BI_GUIDE.md](POWER_BI_GUIDE.md) provide pre-enriched exports and setup instructions for external BI tools (Power BI, Google Looker Studio, or Tableau Public).

## Credits and license

Maintainer: Soumili Banerjee.

Code and documentation are provided under the [MIT License](LICENSE) to the extent the maintainer holds the relevant rights. Dataset credit belongs to Mohammad Talib and its licensing is separate.
