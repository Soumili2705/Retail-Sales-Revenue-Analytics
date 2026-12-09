-- Q05: Overall sales KPIs
SELECT COUNT(*) AS transactions, COUNT(DISTINCT customer_id) AS customers,
       SUM(quantity) AS units_sold, SUM(total_amount) AS total_sales,
       ROUND(AVG(total_amount), 2) AS average_transaction_value
FROM retail_sales;

-- Q06: Category performance
SELECT product_category, COUNT(*) AS transactions, SUM(quantity) AS units_sold,
       SUM(total_amount) AS total_sales
FROM retail_sales
GROUP BY product_category
ORDER BY total_sales DESC, product_category;

-- Q07: Monthly sales trend (ISO date format)
SELECT SUBSTR(CAST(sale_date AS VARCHAR(10)), 1, 7) AS sales_month,
       COUNT(*) AS transactions, SUM(total_amount) AS total_sales
FROM retail_sales
GROUP BY SUBSTR(CAST(sale_date AS VARCHAR(10)), 1, 7)
ORDER BY sales_month;

-- Q08: Customer age group analysis
SELECT CASE WHEN age < 25 THEN 'Under 25'
            WHEN age < 40 THEN '25-39'
            WHEN age < 55 THEN '40-54'
            ELSE '55+' END AS age_group,
       COUNT(*) AS transactions, SUM(total_amount) AS total_sales
FROM retail_sales
GROUP BY CASE WHEN age < 25 THEN 'Under 25'
              WHEN age < 40 THEN '25-39'
              WHEN age < 55 THEN '40-54' ELSE '55+' END
ORDER BY total_sales DESC;

-- Q09: Average purchase value by category
SELECT product_category, ROUND(AVG(total_amount), 2) AS average_purchase
FROM retail_sales
GROUP BY product_category
ORDER BY average_purchase DESC;

-- Q10: Large transactions (threshold is an analysis choice)
SELECT transaction_id, sale_date, product_category, quantity, total_amount
FROM retail_sales
WHERE total_amount >= 1000
ORDER BY total_amount DESC, transaction_id;

-- Q11: Category and gender breakdown
SELECT product_category, gender, COUNT(*) AS transactions,
       SUM(total_amount) AS total_sales
FROM retail_sales
GROUP BY product_category, gender
ORDER BY product_category, gender;

-- Q12: Frequently purchased categories (at least 10 transactions)
SELECT product_category, COUNT(*) AS transactions
FROM retail_sales
GROUP BY product_category
HAVING COUNT(*) >= 10
ORDER BY transactions DESC;

-- Q13: Revenue vs. order share by category
SELECT product_category,
       COUNT(*) AS transactions,
       ROUND(100.0 * COUNT(*) / NULLIF((SELECT COUNT(*) FROM retail_sales), 0), 2) AS order_share_pct,
       SUM(total_amount) AS total_sales,
       ROUND(100.0 * SUM(total_amount) / NULLIF((SELECT SUM(total_amount) FROM retail_sales), 0), 2) AS revenue_share_pct
FROM retail_sales
GROUP BY product_category
ORDER BY revenue_share_pct DESC, product_category;
