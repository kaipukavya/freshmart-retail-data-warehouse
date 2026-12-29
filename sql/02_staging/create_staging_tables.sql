USE retail_staging;

CREATE TABLE IF NOT EXISTS stg_customers (
    customer_id INT NULL,
    customer_name VARCHAR(150) NULL,
    email VARCHAR(150) NULL,
    city VARCHAR(100) NULL,
    state VARCHAR(100) NULL,
    created_at DATETIME NULL,
    updated_at DATETIME NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_products (
    product_id INT NULL,
    product_name VARCHAR(150) NULL,
    category VARCHAR(100) NULL,
    brand VARCHAR(100) NULL,
    unit_price DECIMAL(10, 2) NULL,
    active_flag TINYINT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_stores (
    store_id INT NULL,
    store_name VARCHAR(150) NULL,
    city VARCHAR(100) NULL,
    state VARCHAR(100) NULL,
    store_type VARCHAR(50) NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_orders (
    order_id INT NULL,
    customer_id INT NULL,
    order_timestamp DATETIME NULL,
    store_id INT NULL,
    channel VARCHAR(50) NULL,
    order_status VARCHAR(50) NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_order_items (
    order_item_id INT NULL,
    order_id INT NULL,
    product_id INT NULL,
    quantity INT NULL,
    unit_price DECIMAL(10, 2) NULL,
    discount_amount DECIMAL(10, 2) NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_payments (
    payment_id INT NULL,
    order_id INT NULL,
    payment_method VARCHAR(50) NULL,
    payment_status VARCHAR(50) NULL,
    paid_amount DECIMAL(12, 2) NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_inventory (
    snapshot_date DATE NULL,
    store_id INT NULL,
    product_id INT NULL,
    available_quantity INT NULL,
    reorder_level INT NULL
) ENGINE=InnoDB;