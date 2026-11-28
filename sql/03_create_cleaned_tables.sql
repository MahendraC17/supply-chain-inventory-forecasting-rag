CREATE TABLE IF NOT EXISTS cleaned.customers (
    customer_id text NOT NULL,
    customer_name text,
    segment text,
    city text,
    state text,
    region text,
    credit_days bigint,
    credit_limit_inr numeric(14,2),
    onboarding_date date,
    is_active text
);


CREATE TABLE IF NOT EXISTS cleaned.inventory (
    snapshot_date date NOT NULL,
    product_id text NOT NULL,
    warehouse_id text NOT NULL,
    on_hand_units bigint,
    on_order_units bigint,
    reorder_point bigint,
    safety_stock bigint,
    stockout_days bigint,
    on_hand_units_invalid boolean
);


CREATE TABLE IF NOT EXISTS cleaned.products (
    product_id text NOT NULL,
    product_name text,
    category text,
    brand text,
    vendor_id text,
    unit_cost_inr numeric(12,2),
    mrp_inr numeric(12,2),
    weight_kg numeric(8,3),
    warranty_months bigint,
    return_class text,
    launch_date date,
    discontinue_date date,
    lifecycle_status text
);


CREATE TABLE IF NOT EXISTS cleaned.sales (
    order_id text,
    order_line_id text NOT NULL,
    order_date date,
    customer_id text,
    product_id text,
    warehouse_id text,
    quantity bigint,
    unit_price_inr numeric(12,2),
    discount_pct numeric(5,2),
    promo_flag bigint,
    order_status text,
    return_reason text,
    delivery_days bigint,
    warehouse_id_inferred boolean
);


CREATE TABLE IF NOT EXISTS cleaned.vendors (
    vendor_id text NOT NULL,
    vendor_name text,
    country text,
    contracted_lead_time_days bigint,
    min_order_qty bigint,
    payment_terms_days bigint,
    quality_rating numeric(5,2),
    reported_on_time_pct numeric(5,2),
    category_focus text,
    avg_actual_lead_time_2024 numeric(8,2),
    avg_actual_lead_time_2025 numeric(8,2),
    contract_start date
);


CREATE TABLE IF NOT EXISTS cleaned.warehouses (
    warehouse_id text NOT NULL,
    warehouse_name text,
    city text,
    state text,
    region text,
    capacity_units bigint,
    holding_cost_pct_annual numeric(5,2),
    operating_since date
);

CREATE TABLE IF NOT EXISTS cleaned.forecast_output (
    product_id TEXT NOT NULL,
    week_start DATE NOT NULL,
    forecast_units NUMERIC(14, 6) NOT NULL,
    generated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS cleaned.reorder_recommendation (
    product_id TEXT NOT NULL,
    warehouse_id TEXT NOT NULL,
    snapshot_date DATE NOT NULL,

    safety_stock NUMERIC(12, 2) NOT NULL,
    reorder_point NUMERIC(12, 2) NOT NULL,
    order_up_to_level NUMERIC(12, 2) NOT NULL,

    current_stock NUMERIC(12, 2) NOT NULL,
    incoming_stock NUMERIC(12, 2) NOT NULL,
    recommended_order_qty NUMERIC(12, 2) NOT NULL,

    reason_code TEXT NOT NULL,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);