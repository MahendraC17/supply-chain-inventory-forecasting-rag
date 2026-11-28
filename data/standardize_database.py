from sqlalchemy import text
from db.database import create_database_engine

# This is redundant, have moved this standisation to sql stored pros

def standardize_data_types(connection):
    # Converting columns to their required data types
    queries = [
        # Sales 
        """
        ALTER TABLE cleaned.sales
        ALTER COLUMN order_date TYPE DATE
        USING order_date::DATE
        """,

        """
        ALTER TABLE cleaned.sales
        ALTER COLUMN unit_price_inr TYPE NUMERIC(12,2)
        USING unit_price_inr::NUMERIC(12,2)
        """,

        """
        ALTER TABLE cleaned.sales
        ALTER COLUMN discount_pct TYPE NUMERIC(5,2)
        USING discount_pct::NUMERIC(5,2)
        """,

        # Inventory 
        """
        ALTER TABLE cleaned.inventory
        ALTER COLUMN snapshot_date TYPE DATE
        USING snapshot_date::DATE
        """,

        """
        ALTER TABLE cleaned.products
        ALTER COLUMN launch_date TYPE DATE
        USING launch_date::DATE
        """,

        """
        ALTER TABLE cleaned.products
        ALTER COLUMN discontinue_date TYPE DATE
        USING discontinue_date::DATE
        """,

        # Products 
        """
        ALTER TABLE cleaned.products
        ALTER COLUMN unit_cost_inr TYPE NUMERIC(12,2)
        USING unit_cost_inr::NUMERIC(12,2)
        """,

        """
        ALTER TABLE cleaned.products
        ALTER COLUMN mrp_inr TYPE NUMERIC(12,2)
        USING mrp_inr::NUMERIC(12,2)
        """,

        """
        ALTER TABLE cleaned.products
        ALTER COLUMN weight_kg TYPE NUMERIC(8,3)
        USING weight_kg::NUMERIC(8,3)
        """,

        # Customers 
        """
        ALTER TABLE cleaned.customers
        ALTER COLUMN onboarding_date TYPE DATE
        USING onboarding_date::DATE
        """,

        """
        ALTER TABLE cleaned.customers
        ALTER COLUMN credit_limit_inr TYPE NUMERIC(14,2)
        USING credit_limit_inr::NUMERIC(14,2)
        """,

        # Vendors
        """
        ALTER TABLE cleaned.vendors
        ALTER COLUMN contract_start TYPE DATE
        USING contract_start::DATE
        """,

        """
        ALTER TABLE cleaned.vendors
        ALTER COLUMN quality_rating TYPE NUMERIC(5,2)
        USING quality_rating::NUMERIC(5,2)
        """,

        """
        ALTER TABLE cleaned.vendors
        ALTER COLUMN reported_on_time_pct TYPE NUMERIC(5,2)
        USING reported_on_time_pct::NUMERIC(5,2)
        """,

        """
        ALTER TABLE cleaned.vendors
        ALTER COLUMN avg_actual_lead_time_2024 TYPE NUMERIC(8,2)
        USING avg_actual_lead_time_2024::NUMERIC(8,2)
        """,

        """
        ALTER TABLE cleaned.vendors
        ALTER COLUMN avg_actual_lead_time_2025 TYPE NUMERIC(8,2)
        USING avg_actual_lead_time_2025::NUMERIC(8,2)
        """,

        # Warehouses 
        """
        ALTER TABLE cleaned.warehouses
        ALTER COLUMN operating_since TYPE DATE
        USING operating_since::DATE
        """,

        """
        ALTER TABLE cleaned.warehouses
        ALTER COLUMN holding_cost_pct_annual TYPE NUMERIC(5,2)
        USING holding_cost_pct_annual::NUMERIC(5,2)
        """]

    for query in queries:
        connection.execute(text(query))

    print("Data types standardized")



def add_primary_keys(connection):
    # Primary keys
    primary_keys = {
        "sales": "order_line_id",
        "inventory": "snapshot_date, product_id, warehouse_id",
        "products": "product_id",
        "customers": "customer_id",
        "vendors": "vendor_id",
        "warehouses": "warehouse_id"}

    for table, columns in primary_keys.items():
        constraint_name = f"pk_{table}"

        exists = connection.execute(
            text("""SELECT EXISTS (
                    SELECT 1
                    FROM pg_constraint
                    WHERE conname = :constraint_name)"""),
                {"constraint_name": constraint_name}).scalar()

        if not exists:
            query = f"""ALTER TABLE cleaned.{table}
                ADD CONSTRAINT {constraint_name}
                PRIMARY KEY ({columns})"""
            
            connection.execute(text(query))

    print("Primary keys created.")


def add_foreign_keys(connection):
    # Foreign key
    foreign_keys = [
        ("sales", "customer_id", "customers", "customer_id"),
        ("sales", "product_id", "products", "product_id"),
        ("sales", "warehouse_id", "warehouses", "warehouse_id"),
        ("inventory", "product_id", "products", "product_id"),
        ("inventory", "warehouse_id", "warehouses", "warehouse_id"),
        ("products", "vendor_id", "vendors", "vendor_id")]

    for table, column, reference_table, reference_column in foreign_keys:
        constraint_name = f"fk_{table}_{column}"

        exists = connection.execute(
            text("""SELECT EXISTS (
                    SELECT 1
                    FROM pg_constraint
                    WHERE conname = :constraint_name)"""),
                {"constraint_name": constraint_name}).scalar()

        if not exists:
            query = f"""ALTER TABLE cleaned.{table}
                ADD CONSTRAINT {constraint_name}
                FOREIGN KEY ({column})
                REFERENCES cleaned.{reference_table} ({reference_column})"""
            
            connection.execute(text(query))

    print("Foreign keys created.")


def create_indexes(connection):
    # indexes for frequently queries
    indexes = [
        "CREATE INDEX IF NOT EXISTS idx_sales_order_date ON cleaned.sales(order_date)",
        "CREATE INDEX IF NOT EXISTS idx_sales_customer_id ON cleaned.sales(customer_id)",
        "CREATE INDEX IF NOT EXISTS idx_sales_product_id ON cleaned.sales(product_id)",
        "CREATE INDEX IF NOT EXISTS idx_sales_warehouse_id ON cleaned.sales(warehouse_id)",
        "CREATE INDEX IF NOT EXISTS idx_inventory_snapshot_date ON cleaned.inventory(snapshot_date)",
        "CREATE INDEX IF NOT EXISTS idx_inventory_product_id ON cleaned.inventory(product_id)",
        "CREATE INDEX IF NOT EXISTS idx_inventory_warehouse_id ON cleaned.inventory(warehouse_id)",
        "CREATE INDEX IF NOT EXISTS idx_products_vendor_id ON cleaned.products(vendor_id)"]

    for query in indexes:
        connection.execute(text(query))

    print("Indexes created.")


def main():
    engine = create_database_engine()

    try:
        # Run database changes in one command
        with engine.begin() as connection:
            standardize_data_types(connection)
            add_primary_keys(connection)
            add_foreign_keys(connection)
            create_indexes(connection)

        print("\nDatabase standardization completed successfully.")

    except Exception as error:
        print(f"\nDatabase standardization failed: {error}")
        print("All changes in this transaction have been rolled back.")
        raise

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
