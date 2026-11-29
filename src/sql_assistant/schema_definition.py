
SCHEMA_DEFINITION = """
DATABASE: NorthStar
SCHEMA: cleaned
DATABASE TYPE: PostgreSQL

AVAILABLE TABLES
================

1. customers
Purpose: Customer master data.

Columns:
- customer_id TEXT PRIMARY KEY
- customer_name TEXT
- segment TEXT
- city TEXT
- state TEXT
- region TEXT
- credit_days BIGINT
- credit_limit_inr NUMERIC
- onboarding_date DATE
- is_active TEXT


2. products
Purpose: Product master data.

Columns:
- product_id TEXT PRIMARY KEY
- product_name TEXT
- category TEXT
- brand TEXT
- vendor_id TEXT FOREIGN KEY REFERENCES vendors(vendor_id)
- unit_cost_inr NUMERIC
- mrp_inr NUMERIC
- weight_kg NUMERIC
- warranty_months BIGINT
- return_class TEXT
- launch_date DATE
- discontinue_date DATE
- lifecycle_status TEXT


3. vendors
Purpose: Vendor master data and performance.

Columns:
- vendor_id TEXT PRIMARY KEY
- vendor_name TEXT
- country TEXT
- contracted_lead_time_days BIGINT
- min_order_qty BIGINT
- payment_terms_days BIGINT
- quality_rating NUMERIC
- reported_on_time_pct NUMERIC
- category_focus TEXT
- avg_actual_lead_time_2024 NUMERIC
- avg_actual_lead_time_2025 NUMERIC
- contract_start DATE


4. warehouses
Purpose: Warehouse master data and capacity.

Columns:
- warehouse_id TEXT PRIMARY KEY
- warehouse_name TEXT
- city TEXT
- state TEXT
- region TEXT
- capacity_units BIGINT
- holding_cost_pct_annual NUMERIC
- operating_since DATE


5. sales
Purpose: Historical sales transactions.
Grain: One row per order line.

Columns:
- order_id TEXT
- order_line_id TEXT PRIMARY KEY
- order_date DATE
- customer_id TEXT FOREIGN KEY REFERENCES customers(customer_id)
- product_id TEXT FOREIGN KEY REFERENCES products(product_id)
- warehouse_id TEXT FOREIGN KEY REFERENCES warehouses(warehouse_id)
- quantity BIGINT
- unit_price_inr NUMERIC
- discount_pct NUMERIC
- promo_flag BIGINT
- order_status TEXT
- return_reason TEXT
- delivery_days BIGINT
- warehouse_id_inferred BOOLEAN


6. inventory
Purpose: Inventory snapshots by product and warehouse.
Grain: One row per product, warehouse and snapshot date.

Columns:
- snapshot_date DATE
- product_id TEXT FOREIGN KEY REFERENCES products(product_id)
- warehouse_id TEXT FOREIGN KEY REFERENCES warehouses(warehouse_id)
- on_hand_units BIGINT
- on_order_units BIGINT
- reorder_point BIGINT
- safety_stock BIGINT
- stockout_days BIGINT
- on_hand_units_invalid BOOLEAN

PRIMARY KEY:
(snapshot_date, product_id, warehouse_id)


7. forecast_output
Purpose: Persisted demand forecasts.
Grain: One row per product and forecast week.

Columns:
- product_id TEXT FOREIGN KEY REFERENCES products(product_id)
- week_start DATE
- forecast_units NUMERIC
- generated_at TIMESTAMP

PRIMARY KEY:
(product_id, week_start)


8. reorder_recommendation
Purpose: Inventory replenishment recommendations.
Grain: One row per product, warehouse and snapshot date.

Columns:
- product_id TEXT FOREIGN KEY REFERENCES products(product_id)
- warehouse_id TEXT FOREIGN KEY REFERENCES warehouses(warehouse_id)
- snapshot_date DATE
- safety_stock NUMERIC
- reorder_point NUMERIC
- order_up_to_level NUMERIC
- current_stock NUMERIC
- incoming_stock NUMERIC
- recommended_order_qty NUMERIC
- reason_code TEXT
- created_at TIMESTAMP

PRIMARY KEY:
(product_id, warehouse_id, snapshot_date)


AVAILABLE VIEWS
===============

9. vw_weekly_sku_sales
Purpose: Historical weekly sales aggregated by product.

Columns:
- week_start DATE
- product_id TEXT
- shipped_units NUMERIC
- net_revenue NUMERIC
- stockout_days NUMERIC
- promo_days BIGINT


10. vw_forecasting_history
Purpose: Historical weekly demand and lifecycle information.

Columns:
- week_start DATE
- product_id TEXT
- shipped_units NUMERIC
- net_revenue NUMERIC
- stockout_days NUMERIC
- stockout_flag INTEGER
- promo_days BIGINT
- launch_date DATE
- discontinue_date DATE
- active_period_start DATE
- active_period_end DATE
- active_days_in_week INTEGER
- partial_lifecycle_week INTEGER


11. vw_future_forecast_calendar
Purpose: Future promotional and product lifecycle calendar.

Columns:
- week_start DATE
- product_id TEXT
- month INTEGER
- week_of_year INTEGER
- promo_event TEXT
- promo_days INTEGER
- guideline_uplift NUMERIC
- launch_date DATE
- discontinue_date DATE
- is_active BOOLEAN
- active_days_in_week INTEGER
- product_age_weeks INTEGER


12. vw_forecast_features
Purpose: Historical forecasting features used by demand models.

Columns:
- week_start DATE
- product_id TEXT
- shipped_units NUMERIC
- lag_1 NUMERIC
- lag_4 NUMERIC
- lag_52 NUMERIC
- rolling_avg_4 NUMERIC
- rolling_avg_8 NUMERIC
- rolling_avg_13 NUMERIC
- month INTEGER
- week_of_year INTEGER
- promo_days BIGINT
- launch_date DATE
- discontinue_date DATE
- active_days_in_week INTEGER
- product_age_weeks INTEGER
- stockout_days NUMERIC
- stockout_flag INTEGER


RELATIONSHIPS
=============

vendors.vendor_id
    -> products.vendor_id

products.product_id
    -> sales.product_id

products.product_id
    -> inventory.product_id

products.product_id
    -> forecast_output.product_id

products.product_id
    -> reorder_recommendation.product_id

customers.customer_id
    -> sales.customer_id

warehouses.warehouse_id
    -> sales.warehouse_id

warehouses.warehouse_id
    -> inventory.warehouse_id

warehouses.warehouse_id
    -> reorder_recommendation.warehouse_id


BUSINESS RULES
==============

1. All database objects must be referenced using the cleaned schema.

2. Use only the tables and views listed above.

3. Inventory is a historical snapshot table.
   Never sum inventory across different snapshot dates.
   For current inventory questions, use the latest relevant snapshot.

4. Inventory must be aggregated at the appropriate
   product, warehouse and snapshot-date grain.

5. Forecast output is at product-week grain.
   Do not treat weekly forecasts as daily or monthly values.

6. Reorder recommendations are at product-warehouse-snapshot grain.

7. Sales contains one row per order line.
   Use order_line_id as its unique identifier.

8. When joining tables with different granularities,
   aggregate them appropriately before joining to avoid
   multiplying records.

9. Use actual database values.
   Never invent table names, columns or business figures.

10. Monetary values are denominated in INR.

11. Do not assume that NULL values are equivalent to zero.

12. Exclude internal feature-engineering and backtesting
    objects unless explicitly made available later.
"""
