USE retail_data_warehouse;

CREATE TABLE IF NOT EXISTS fm_dim_date (
    date_key INT NOT NULL,
    full_date DATE NOT NULL,
    day_number TINYINT NOT NULL,
    month_number TINYINT NOT NULL,
    month_name VARCHAR(12) NOT NULL,
    quarter_number TINYINT NOT NULL,
    year_number SMALLINT NOT NULL,
    weekday_number TINYINT NOT NULL,
    weekday_name VARCHAR(12) NOT NULL,
    is_weekend BOOLEAN NOT NULL,
    PRIMARY KEY (date_key),
    UNIQUE KEY uq_fm_dim_date_full_date (full_date)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fm_dim_customer (
    customer_key BIGINT NOT NULL AUTO_INCREMENT,
    source_customer_id INT NOT NULL,
    customer_name VARCHAR(150) NOT NULL,
    email VARCHAR(150) NULL,
    city VARCHAR(100) NULL,
    state VARCHAR(100) NULL,
    created_at DATETIME NULL,
    updated_at DATETIME NULL,
    PRIMARY KEY (customer_key),
    UNIQUE KEY uq_fm_dim_customer_source_id (source_customer_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fm_dim_product (
    product_key BIGINT NOT NULL AUTO_INCREMENT,
    source_product_id INT NOT NULL,
    product_name VARCHAR(150) NOT NULL,
    category VARCHAR(100) NULL,
    brand VARCHAR(100) NULL,
    unit_price DECIMAL(10, 2) NOT NULL,
    active_flag BOOLEAN NOT NULL,
    PRIMARY KEY (product_key),
    UNIQUE KEY uq_fm_dim_product_source_id (source_product_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fm_dim_store (
    store_key BIGINT NOT NULL AUTO_INCREMENT,
    source_store_id INT NOT NULL,
    store_name VARCHAR(150) NOT NULL,
    city VARCHAR(100) NULL,
    state VARCHAR(100) NULL,
    store_type VARCHAR(50) NULL,
    PRIMARY KEY (store_key),
    UNIQUE KEY uq_fm_dim_store_source_id (source_store_id)
) ENGINE=InnoDB;