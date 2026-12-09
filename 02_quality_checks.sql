-- Q01: Record count and coverage
SELECT COUNT(*) AS transaction_count, MIN(sale_date) AS first_date,
       MAX(sale_date) AS last_date
FROM retail_sales;

-- Q02: Duplicate transaction IDs (expected no rows)
SELECT transaction_id, COUNT(*) AS occurrences
FROM retail_sales
GROUP BY transaction_id
HAVING COUNT(*) > 1;

-- Q03: Missing or blank fields (expected zero)
SELECT COUNT(*) AS missing_records
FROM retail_sales
WHERE transaction_id IS NULL OR sale_date IS NULL OR customer_id IS NULL
   OR TRIM(customer_id) = '' OR gender IS NULL OR TRIM(gender) = ''
   OR age IS NULL OR product_category IS NULL OR TRIM(product_category) = ''
   OR quantity IS NULL OR unit_price IS NULL OR total_amount IS NULL;

-- Q04: Sales arithmetic mismatch (expected zero)
SELECT COUNT(*) AS invalid_totals
FROM retail_sales
WHERE ABS(total_amount - quantity * unit_price) > 0.005;
