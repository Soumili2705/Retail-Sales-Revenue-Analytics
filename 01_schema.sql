-- Retail Sales & Revenue Analytics | Fresh implementation
CREATE TABLE IF NOT EXISTS retail_sales (
    transaction_id INTEGER PRIMARY KEY,
    sale_date DATE NOT NULL,
    customer_id VARCHAR(30) NOT NULL,
    gender VARCHAR(20) NOT NULL,
    age INTEGER NOT NULL CHECK (age > 0),
    product_category VARCHAR(50) NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price DECIMAL(12,2) NOT NULL CHECK (unit_price >= 0),
    total_amount DECIMAL(12,2) NOT NULL CHECK (total_amount >= 0)
);
