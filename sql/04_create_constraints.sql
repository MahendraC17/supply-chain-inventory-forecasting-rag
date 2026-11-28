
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

END $$;
