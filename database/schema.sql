-- BharatBI star schema. Running this file again rebuilds every table from zero.
DROP VIEW IF EXISTS v_sales;
DROP TABLE IF EXISTS fact_reviews, fact_returns, fact_deliveries,
                     fact_order_items, fact_orders,
                     dim_customer, dim_product, dim_date;

-- ---------- DIMENSIONS: who, what, when ----------
CREATE TABLE dim_date (
    date_day     DATE PRIMARY KEY,
    year         INT  NOT NULL,
    quarter      INT  NOT NULL,
    month        INT  NOT NULL,
    month_name   VARCHAR(50) NOT NULL,
    month_start  DATE NOT NULL,
    is_weekend   BOOLEAN NOT NULL
);

CREATE TABLE dim_customer (
    customer_id          VARCHAR(20) PRIMARY KEY,
    signup_date          DATE NOT NULL,
    gender               VARCHAR(50),
    age                  INT,            -- about 1% missing, left as NULL
    age_group            VARCHAR(50),
    state                VARCHAR(50),
    city                 VARCHAR(50),
    customer_segment     VARCHAR(50),
    preferred_device     VARCHAR(50),
    acquisition_channel  VARCHAR(50)
);

CREATE TABLE dim_product (
    product_id    VARCHAR(20) PRIMARY KEY,
    product_name  VARCHAR(150) NOT NULL,         -- not unique: always group by product_id
    category      VARCHAR(50) NOT NULL,
    subcategory   VARCHAR(50),
    brand         VARCHAR(50),
    price         DECIMAL(12,2) NOT NULL,
    cost_price    DECIMAL(12,2) NOT NULL
);

-- ---------- FACTS: what happened ----------
-- One row per ORDER. Payment is 1:1 with the order, so it lives here too.
CREATE TABLE fact_orders (
    order_id           VARCHAR(20) PRIMARY KEY,
    customer_id        VARCHAR(20) NOT NULL,
    order_date         DATE NOT NULL,
    order_status       VARCHAR(50) NOT NULL,    -- Delivered / Returned / Cancelled / Failed / Processing
    delivery_state     VARCHAR(50) NOT NULL,
    delivery_city      VARCHAR(50) NOT NULL,
    marketing_channel  VARCHAR(50),
    coupon_code        VARCHAR(50),             -- NULL = no coupon used
    subtotal           DECIMAL(12,2) NOT NULL,  -- after discount, before tax and shipping
    shipping_fee       DECIMAL(12,2) NOT NULL,
    tax_amount         DECIMAL(12,2) NOT NULL,
    final_amount       DECIMAL(12,2) NOT NULL,
    payment_method     VARCHAR(50),
    payment_status     VARCHAR(50),
    FOREIGN KEY (customer_id) REFERENCES dim_customer (customer_id),
    FOREIGN KEY (order_date) REFERENCES dim_date (date_day)
);

-- One row per PRODUCT LINE inside an order.
CREATE TABLE fact_order_items (
    order_item_id  VARCHAR(20) PRIMARY KEY,
    order_id       VARCHAR(20) NOT NULL,
    product_id     VARCHAR(20) NOT NULL,
    quantity       INT  NOT NULL CHECK (quantity > 0),
    unit_price     DECIMAL(12,2) NOT NULL,
    discount_pct   DECIMAL(5,2)  NOT NULL,
    item_revenue   DECIMAL(12,2) NOT NULL,
    item_cost      DECIMAL(12,2) NOT NULL,
    profit         DECIMAL(12,2) NOT NULL,
    FOREIGN KEY (order_id) REFERENCES fact_orders (order_id),
    FOREIGN KEY (product_id) REFERENCES dim_product (product_id)
);

-- One row per SHIPPED ORDER.
CREATE TABLE fact_deliveries (
    shipment_id             VARCHAR(20) PRIMARY KEY,
    order_id                VARCHAR(20) NOT NULL UNIQUE,
    warehouse_city          VARCHAR(50),
    shipping_method         VARCHAR(50) NOT NULL,
    dispatch_date           DATE NOT NULL,
    expected_delivery_date  DATE NOT NULL,
    actual_delivery_date    DATE,        -- NULL = cancelled in transit
    is_late                 BOOLEAN,     -- actual > expected; NULL if never delivered
    is_reliable             BOOLEAN NOT NULL, -- FALSE for last 14 days, whose dates are cut off
    FOREIGN KEY (order_id) REFERENCES fact_orders (order_id)
);

-- One row per RETURN REQUEST.
CREATE TABLE fact_returns (
    return_id      VARCHAR(20) PRIMARY KEY,
    order_id       VARCHAR(20) NOT NULL,
    product_id     VARCHAR(20) NOT NULL,
    return_date    DATE NOT NULL,
    return_reason  VARCHAR(50),
    refund_amount  DECIMAL(12,2) NOT NULL,
    return_status  VARCHAR(50),
    is_valid       BOOLEAN NOT NULL, -- FALSE if the order was never delivered
    FOREIGN KEY (order_id) REFERENCES fact_orders (order_id),
    FOREIGN KEY (product_id) REFERENCES dim_product (product_id)
);

-- One row per REVIEW.
CREATE TABLE fact_reviews (
    review_id    VARCHAR(20) PRIMARY KEY,
    order_id     VARCHAR(20) NOT NULL,
    product_id   VARCHAR(20) NOT NULL,
    review_date  DATE NOT NULL,
    rating       INT  NOT NULL CHECK (rating BETWEEN 1 AND 5),
    sentiment    VARCHAR(50) NOT NULL,
    is_valid     BOOLEAN NOT NULL, -- FALSE if written before delivery
    FOREIGN KEY (order_id) REFERENCES fact_orders (order_id),
    FOREIGN KEY (product_id) REFERENCES dim_product (product_id)
);

-- MySQL creates an index for every primary key and foreign key by itself.

-- ---------- ONE DEFINITION OF A SALE ----------
-- Revenue = item_revenue of DELIVERED orders (after discount, before tax and shipping).
-- One row per product line, so SUM(item_revenue) never double-counts.
-- Count orders with COUNT(DISTINCT order_id).
CREATE VIEW v_sales AS
SELECT i.order_item_id, i.order_id, o.customer_id, o.order_date, d.month_start, d.year,
       o.delivery_state, o.delivery_city,
       i.product_id, p.product_name, p.category, p.brand,
       i.quantity, i.discount_pct, i.item_revenue, i.item_cost, i.profit
FROM fact_order_items i
JOIN fact_orders  o ON o.order_id   = i.order_id
JOIN dim_product  p ON p.product_id = i.product_id
JOIN dim_date     d ON d.date_day   = o.order_date
WHERE o.order_status = 'Delivered';
