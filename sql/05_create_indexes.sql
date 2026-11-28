CREATE INDEX IF NOT EXISTS idx_sales_order_date
ON cleaned.sales(order_date);

CREATE INDEX IF NOT EXISTS idx_sales_customer_id
ON cleaned.sales(customer_id);

CREATE INDEX IF NOT EXISTS idx_sales_product_id
ON cleaned.sales(product_id);

CREATE INDEX IF NOT EXISTS idx_sales_warehouse_id
ON cleaned.sales(warehouse_id);

CREATE INDEX IF NOT EXISTS idx_inventory_snapshot_date
ON cleaned.inventory(snapshot_date);

CREATE INDEX IF NOT EXISTS idx_inventory_product_id
ON cleaned.inventory(product_id);

CREATE INDEX IF NOT EXISTS idx_inventory_warehouse_id
ON cleaned.inventory(warehouse_id);

CREATE INDEX IF NOT EXISTS idx_products_vendor_id
ON cleaned.products(vendor_id);

CREATE INDEX IF NOT EXISTS idx_forecast_output_week
    ON cleaned.forecast_output (week_start);

CREATE INDEX IF NOT EXISTS idx_reorder_recommendation_warehouse
    ON cleaned.reorder_recommendation (warehouse_id);

CREATE INDEX IF NOT EXISTS idx_reorder_recommendation_product
    ON cleaned.reorder_recommendation (product_id);
