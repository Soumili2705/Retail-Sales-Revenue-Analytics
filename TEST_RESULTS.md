# Verification

Engine: Python standard-library SQLite. Dataset: included 13-row excerpt only. All 12 queries executed successfully, with zero missing records and zero arithmetic mismatches. Duplicate transaction IDs are constrained by the primary key. Category, month, age-group and category/gender totals reconcile with overall sales. The full Kaggle download was unavailable in the creation environment. PostgreSQL and Power BI have not been executed here.

To reproduce: `python3 run_project.py --sample`. To validate the complete dataset, download it into `data/` and run `python3 run_project.py`.

Additional runner checks (all passed): valid subset, duplicate ID, missing field, incorrect total, negative quantity, invalid date, empty file with header. Invalid inputs were rejected as expected.
