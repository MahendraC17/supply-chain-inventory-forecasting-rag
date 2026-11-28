CREATE TABLE IF NOT EXISTS raw.customers (
    customer_id text,
    customer_name text,
    segment text,
    city text,
    state text,
    region text,
    credit_days text,
    credit_limit_inr text,
    onboarding_date text,
    is_active text
);


CREATE TABLE IF NOT EXISTS raw.inventory (
    snapshot_date text,
    product_id text,
    warehouse_id text,
    on_hand_units text,
    on_order_units text,
    reorder_point text,
    safety_stock text,
    stockout_days text
);



CREATE TABLE IF NOT EXISTS raw.products (
    product_id text,
    product_name text,
    category text,
    brand text,
    vendor_id text,
    unit_cost_inr text,
    mrp_inr text,
    weight_kg text,
    warranty_months text,
    return_class text,
    launch_date text,
    discontinue_date text,
    lifecycle_status text
);




CREATE TABLE IF NOT EXISTS raw.sales (
    order_id text,
    order_line_id text,
    order_date text,
    customer_id text,
    product_id text,
    warehouse_id text,
    quantity text,
    unit_price_inr text,
    discount_pct text,
    promo_flag text,
    order_status text,
    return_reason text,
    delivery_days text
);



CREATE TABLE IF NOT EXISTS raw.vendors (
    vendor_id text,
    vendor_name text,
    country text,
    contracted_lead_time_days text,
    min_order_qty text,
    payment_terms_days text,
    quality_rating text,
    reported_on_time_pct text,
    category_focus text,
    avg_actual_lead_time_2024 text,
    avg_actual_lead_time_2025 text,
    contract_start text
);



CREATE TABLE IF NOT EXISTS raw.warehouses (
    warehouse_id text,
    warehouse_name text,
    city text,
    state text,
    region text,
    capacity_units text,
    holding_cost_pct_annual text,
    operating_since text
);