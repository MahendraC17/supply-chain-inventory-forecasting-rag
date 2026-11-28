
DO $$
BEGIN

    -- PRIMARY KEYS

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'pk_customers'
        AND conrelid = 'cleaned.customers'::regclass
    ) THEN
        ALTER TABLE cleaned.customers
        ADD CONSTRAINT pk_customers PRIMARY KEY (customer_id);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'pk_inventory'
        AND conrelid = 'cleaned.inventory'::regclass
    ) THEN
        ALTER TABLE cleaned.inventory
        ADD CONSTRAINT pk_inventory PRIMARY KEY
        (snapshot_date, product_id, warehouse_id);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'pk_products'
        AND conrelid = 'cleaned.products'::regclass
    ) THEN
        ALTER TABLE cleaned.products
        ADD CONSTRAINT pk_products PRIMARY KEY (product_id);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'pk_sales'
        AND conrelid = 'cleaned.sales'::regclass
    ) THEN
        ALTER TABLE cleaned.sales
        ADD CONSTRAINT pk_sales PRIMARY KEY (order_line_id);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'pk_vendors'
        AND conrelid = 'cleaned.vendors'::regclass
    ) THEN
        ALTER TABLE cleaned.vendors
        ADD CONSTRAINT pk_vendors PRIMARY KEY (vendor_id);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'pk_warehouses'
        AND conrelid = 'cleaned.warehouses'::regclass
    ) THEN
        ALTER TABLE cleaned.warehouses
        ADD CONSTRAINT pk_warehouses PRIMARY KEY (warehouse_id);
    END IF;


    -- FOREIGN KEYS

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_inventory_product_id'
        AND conrelid = 'cleaned.inventory'::regclass
    ) THEN
        ALTER TABLE cleaned.inventory
        ADD CONSTRAINT fk_inventory_product_id
        FOREIGN KEY (product_id)
        REFERENCES cleaned.products(product_id);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_inventory_warehouse_id'
        AND conrelid = 'cleaned.inventory'::regclass
    ) THEN
        ALTER TABLE cleaned.inventory
        ADD CONSTRAINT fk_inventory_warehouse_id
        FOREIGN KEY (warehouse_id)
        REFERENCES cleaned.warehouses(warehouse_id);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_products_vendor_id'
        AND conrelid = 'cleaned.products'::regclass
    ) THEN
        ALTER TABLE cleaned.products
        ADD CONSTRAINT fk_products_vendor_id
        FOREIGN KEY (vendor_id)
        REFERENCES cleaned.vendors(vendor_id);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_sales_customer_id'
        AND conrelid = 'cleaned.sales'::regclass
    ) THEN
        ALTER TABLE cleaned.sales
        ADD CONSTRAINT fk_sales_customer_id
        FOREIGN KEY (customer_id)
        REFERENCES cleaned.customers(customer_id);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_sales_product_id'
        AND conrelid = 'cleaned.sales'::regclass
    ) THEN
        ALTER TABLE cleaned.sales
        ADD CONSTRAINT fk_sales_product_id
        FOREIGN KEY (product_id)
        REFERENCES cleaned.products(product_id);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_sales_warehouse_id'
        AND conrelid = 'cleaned.sales'::regclass
    ) THEN
        ALTER TABLE cleaned.sales
        ADD CONSTRAINT fk_sales_warehouse_id
        FOREIGN KEY (warehouse_id)
        REFERENCES cleaned.warehouses(warehouse_id);
    END IF;

        -- FORECAST OUTPUT CONSTRAINTS

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'pk_forecast_output'
        AND conrelid = 'cleaned.forecast_output'::regclass
    ) THEN
        ALTER TABLE cleaned.forecast_output
        ADD CONSTRAINT pk_forecast_output
        PRIMARY KEY (product_id, week_start);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_forecast_product'
        AND conrelid = 'cleaned.forecast_output'::regclass
    ) THEN
        ALTER TABLE cleaned.forecast_output
        ADD CONSTRAINT fk_forecast_product
        FOREIGN KEY (product_id)
        REFERENCES cleaned.products(product_id);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'chk_forecast_units'
        AND conrelid = 'cleaned.forecast_output'::regclass
    ) THEN
        ALTER TABLE cleaned.forecast_output
        ADD CONSTRAINT chk_forecast_units
        CHECK (forecast_units >= 0);
    END IF;


    -- REORDER RECOMMENDATION CONSTRAINTS

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'pk_reorder_recommendation'
        AND conrelid = 'cleaned.reorder_recommendation'::regclass
    ) THEN
        ALTER TABLE cleaned.reorder_recommendation
        ADD CONSTRAINT pk_reorder_recommendation
        PRIMARY KEY (product_id, warehouse_id, snapshot_date);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_recommendation_product'
        AND conrelid = 'cleaned.reorder_recommendation'::regclass
    ) THEN
        ALTER TABLE cleaned.reorder_recommendation
        ADD CONSTRAINT fk_recommendation_product
        FOREIGN KEY (product_id)
        REFERENCES cleaned.products(product_id);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_recommendation_warehouse'
        AND conrelid = 'cleaned.reorder_recommendation'::regclass
    ) THEN
        ALTER TABLE cleaned.reorder_recommendation
        ADD CONSTRAINT fk_recommendation_warehouse
        FOREIGN KEY (warehouse_id)
        REFERENCES cleaned.warehouses(warehouse_id);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'chk_safety_stock'
        AND conrelid = 'cleaned.reorder_recommendation'::regclass
    ) THEN
        ALTER TABLE cleaned.reorder_recommendation
        ADD CONSTRAINT chk_safety_stock
        CHECK (safety_stock >= 0);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'chk_reorder_point'
        AND conrelid = 'cleaned.reorder_recommendation'::regclass
    ) THEN
        ALTER TABLE cleaned.reorder_recommendation
        ADD CONSTRAINT chk_reorder_point
        CHECK (reorder_point >= 0);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'chk_order_up_to_level'
        AND conrelid = 'cleaned.reorder_recommendation'::regclass
    ) THEN
        ALTER TABLE cleaned.reorder_recommendation
        ADD CONSTRAINT chk_order_up_to_level
        CHECK (order_up_to_level >= 0);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'chk_recommended_order_qty'
        AND conrelid = 'cleaned.reorder_recommendation'::regclass
    ) THEN
        ALTER TABLE cleaned.reorder_recommendation
        ADD CONSTRAINT chk_recommended_order_qty
        CHECK (recommended_order_qty >= 0);
    END IF;

END $$;
