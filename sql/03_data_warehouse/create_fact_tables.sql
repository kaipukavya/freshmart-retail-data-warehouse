USE retail_data_warehouse;

CREATE TABLE IF NOT EXISTS fm_fact_sales (
    sales_key BIGINT NOT NULL AUTO_INCREMENT,
    source_order_item_id INT NOT NULL,
    source_order_id INT NOT NULL,
    date_key INT NOT NULL,
    customer_key BIGINT NOT NULL,
    product_key BIGINT NOT NULL,
    store_key BIGINT NOT NULL,
    channel VARCHAR(50) NOT NULL,
    order_status VARCHAR(50) NOT NULL,
    quantity INT NOT NULL,
    unit_price DECIMAL(10, 2) NOT NULL,
    discount_amount DECIMAL(10, 2) NOT NULL,
    gross_amount DECIMAL(12, 2) NOT NULL,
    net_amount DECIMAL(12, 2) NOT NULL,
    PRIMARY KEY (sales_key),
    UNIQUE KEY uq_fm_fact_sales_source_item (source_order_item_id),
    KEY ix_fm_fact_sales_date (date_key),
    KEY ix_fm_fact_sales_customer (customer_key),
    KEY ix_fm_fact_sales_product (product_key),
    KEY ix_fm_fact_sales_store (store_key),
    CONSTRAINT fk_fm_sales_date FOREIGN KEY (date_key) REFERENCES fm_dim_date(date_key),
    CONSTRAINT fk_fm_sales_customer FOREIGN KEY (customer_key) REFERENCES fm_dim_customer(customer_key),
    CONSTRAINT fk_fm_sales_product FOREIGN KEY (product_key) REFERENCES fm_dim_product(product_key),
    CONSTRAINT fk_fm_sales_store FOREIGN KEY (store_key) REFERENCES fm_dim_store(store_key)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fm_fact_payment (
    payment_key BIGINT NOT NULL AUTO_INCREMENT,
    source_payment_id INT NOT NULL,
    source_order_id INT NOT NULL,
    order_date_key INT NOT NULL,
    customer_key BIGINT NOT NULL,
    store_key BIGINT NOT NULL,
    payment_method VARCHAR(50) NOT NULL,
    payment_status VARCHAR(50) NOT NULL,
    paid_amount DECIMAL(12, 2) NOT NULL,
    PRIMARY KEY (payment_key),
    UNIQUE KEY uq_fm_fact_payment_source_id (source_payment_id),
    KEY ix_fm_fact_payment_date (order_date_key),
    KEY ix_fm_fact_payment_customer (customer_key),
    KEY ix_fm_fact_payment_store (store_key),
    CONSTRAINT fk_fm_payment_date FOREIGN KEY (order_date_key) REFERENCES fm_dim_date(date_key),
    CONSTRAINT fk_fm_payment_customer FOREIGN KEY (customer_key) REFERENCES fm_dim_customer(customer_key),
    CONSTRAINT fk_fm_payment_store FOREIGN KEY (store_key) REFERENCES fm_dim_store(store_key)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fm_fact_inventory_snapshot (
    inventory_key BIGINT NOT NULL AUTO_INCREMENT,
    snapshot_date_key INT NOT NULL,
    product_key BIGINT NOT NULL,
    store_key BIGINT NOT NULL,
    available_quantity INT NOT NULL,
    reorder_level INT NOT NULL,
    PRIMARY KEY (inventory_key),
    UNIQUE KEY uq_fm_fact_inventory_grain (snapshot_date_key, product_key, store_key),
    KEY ix_fm_fact_inventory_product (product_key),
    KEY ix_fm_fact_inventory_store (store_key),
    CONSTRAINT fk_fm_inventory_date FOREIGN KEY (snapshot_date_key) REFERENCES fm_dim_date(date_key),
    CONSTRAINT fk_fm_inventory_product FOREIGN KEY (product_key) REFERENCES fm_dim_product(product_key),
    CONSTRAINT fk_fm_inventory_store FOREIGN KEY (store_key) REFERENCES fm_dim_store(store_key)
) ENGINE=InnoDB;