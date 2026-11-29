from pathlib import Path
import pandas as pd

def main():
    # File paths
    project_folder = Path(__file__).resolve().parents[1]

    raw_folder = project_folder / "data" / "raw"
    processed_folder = project_folder / "data" / "processed"

    processed_folder.mkdir(parents=True, exist_ok=True)


    # --------------------------------------------------
    # Loading raw datasets
    # --------------------------------------------------

    print("\nStarting data cleaning")

    try:
        required_files = [
            "sales.csv",
            "inventory.csv",
            "products.csv",
            "customers.csv",
            "vendors.csv",
            "warehouses.csv"]

        missing_files = [
            file for file in required_files
            if not (raw_folder / file).exists()]

        if missing_files:
            raise FileNotFoundError(
                f"Missing raw files: {missing_files}")

        # Reading the csv and reading the id columns as string
        sales = pd.read_csv(
            raw_folder / "sales.csv",
            dtype={
                "order_id": "string",
                "order_line_id": "string",
                "customer_id": "string",
                "product_id": "string",
                "warehouse_id": "string"})

        inventory = pd.read_csv(
            raw_folder / "inventory.csv",
            dtype={
                "product_id": "string",
                "warehouse_id": "string"})

        products = pd.read_csv(
            raw_folder / "products.csv",
            dtype={
                "product_id": "string",
                "vendor_id": "string"})

        customers = pd.read_csv(
            raw_folder / "customers.csv",
            dtype={"customer_id": "string"})

        vendors = pd.read_csv(
            raw_folder / "vendors.csv",
            dtype={"vendor_id": "string"})

        warehouses = pd.read_csv(
            raw_folder / "warehouses.csv",
            dtype={"warehouse_id": "string"})

        datasets = {
            "sales": sales,
            "inventory": inventory,
            "products": products,
            "customers": customers,
            "vendors": vendors,
            "warehouses": warehouses}

        print("\nRaw datasets loaded successfully.")

        for name, df in datasets.items():
            print(f"{name}: {df.shape[0]} rows, {df.shape[1]} columns")

    except Exception as e:
        print(f"\nError loading datasets: {e}")
        raise

    # --------------------------------------------------
    # Validating required columns
    # --------------------------------------------------

    required_columns = {
        "sales": [
            "order_id", "order_line_id", "order_date",
            "customer_id", "product_id", "warehouse_id",
            "quantity", "order_status"
        ],
        "inventory": [
            "snapshot_date", "product_id", "warehouse_id",
            "on_hand_units", "stockout_days"
        ],
        "products": [
            "product_id", "vendor_id", "brand",
            "launch_date", "discontinue_date"
        ],
        "customers": ["customer_id"],
        "vendors": ["vendor_id"],
        "warehouses": ["warehouse_id"]}

    try:
        for name, columns in required_columns.items():
            missing_columns = [
                column for column in columns
                if column not in datasets[name].columns]

            if missing_columns:
                raise ValueError(
                    f"{name} is missing columns: {missing_columns}")

        print("\nRequired column validation passed.")

    except Exception as e:
        print(f"\nColumn validation failed: {e}")
        raise


    # --------------------------------------------------
    # Standardising te ID columns
    # --------------------------------------------------

    try:
        id_columns = {
            "sales": [
                "order_id", "order_line_id", "customer_id",
                "product_id", "warehouse_id"
            ],
            "inventory": ["product_id", "warehouse_id"],
            "products": ["product_id", "vendor_id"],
            "customers": ["customer_id"],
            "vendors": ["vendor_id"],
            "warehouses": ["warehouse_id"]}

        for name, columns in id_columns.items():
            for column in columns:
                datasets[name][column] = (
                    datasets[name][column]
                    .astype("string")
                    .str.strip()
                    .str.upper())

        print("\nID standardisation completed.")

    except Exception as e:
        print(f"\nID standardisation failed: {e}")
        raise


    # --------------------------------------------------
    # Cleaning sales data
    # --------------------------------------------------

    try:
        sales_before = len(sales)

        sales_duplicates = sales.duplicated(
            subset=["order_line_id"]).sum()

        sales = sales.drop_duplicates(
            subset=["order_line_id"],
            keep="first").copy()

        print(f"\nSales duplicates removed: {sales_duplicates}")

        # Excluding identified test records
        # This is being removed by an assumption that they're test records and not a real data
        # In an ideal env, they will be kept in processed data but won't be included in any
        # analytics or modelling.
        p999_records = sales["product_id"] == "P999"
        c9999_records = sales["customer_id"] == "C9999"

        overlapping_test_records = (p999_records & c9999_records).sum()

        test_records = p999_records | c9999_records
        test_records_removed = test_records.sum()

        sales = sales[~test_records].copy()

        print(f"P999 records: {p999_records.sum()}")
        print(f"C9999 records: {c9999_records.sum()}")
        print(f"Records appearing in both groups: {overlapping_test_records}")
        print(f"Total test records removed: {test_records_removed}")

        # Infering missing warehouse IDs using other lines in the same order
        sales["warehouse_id_inferred"] = False

        known_warehouses = (
            sales[sales["warehouse_id"].notna()]
            .groupby("order_id")["warehouse_id"]
            .agg(["nunique", "first"]))

        unique_order_warehouses = known_warehouses[
            known_warehouses["nunique"] == 1
        ]["first"]

        missing_warehouse = sales["warehouse_id"].isna()

        sales.loc[missing_warehouse, "warehouse_id"] = (
            sales.loc[missing_warehouse, "order_id"]
            .map(unique_order_warehouses))

        inferred_mask = (
            missing_warehouse &
            sales["warehouse_id"].notna())

        sales.loc[inferred_mask, "warehouse_id_inferred"] = True

        warehouse_ids_inferred = inferred_mask.sum()
        warehouse_ids_still_missing = sales["warehouse_id"].isna().sum()

        print(f"Warehouse IDs inferred: {warehouse_ids_inferred}")
        print(f"Warehouse IDs still missing: {warehouse_ids_still_missing}")

        print(f"Sales rows: {sales_before} before cleaning, "
            f"{len(sales)} after cleaning")

    except Exception as e:
        print(f"\nSales cleaning failed: {e}")
        raise


    # --------------------------------------------------
    # Cleaning inventory data
    # --------------------------------------------------

    try:
        inventory_before = len(inventory)

        inventory_duplicates = inventory.duplicated(
            subset=["snapshot_date", "product_id", "warehouse_id"]).sum()

        inventory = inventory.drop_duplicates(
            subset=["snapshot_date", "product_id", "warehouse_id"],
            keep="first").copy()

        print(f"\nInventory duplicates removed: {inventory_duplicates}")

        # Flag negative on-hand quantities into a new feature
        inventory["on_hand_units_invalid"] = (
            inventory["on_hand_units"] < 0)

        negative_inventory_count = (
            inventory["on_hand_units_invalid"].sum())

        print(f"Negative inventory records flagged: {negative_inventory_count}")

        print(
            f"Inventory rows: {inventory_before} before cleaning, "
            f"{len(inventory)} after cleaning")

    except Exception as e:
        print(f"\nInventory cleaning failed: {e}")
        raise


    # --------------------------------------------------
    # Cleaning product master
    # --------------------------------------------------

    try:
        # Recovering missing brands from product documentation
        brand_imputations = {
            "P017": "ChefMate",
            "P036": "StyleEdge"}

        brands_imputed = 0

        for product_id, brand in brand_imputations.items():

            missing_brand = (
                (products["product_id"] == product_id) &
                (products["brand"].isna()))

            brands_imputed += missing_brand.sum()

            products.loc[missing_brand, "brand"] = brand

        print(f"Product brands imputed: {brands_imputed}")

    except Exception as e:
        print(f"\nProduct cleaning failed: {e}")
        raise


    # --------------------------------------------------
    # Updating cleaned datasets
    # --------------------------------------------------

    datasets = {
        "sales": sales,
        "inventory": inventory,
        "products": products,
        "customers": customers,
        "vendors": vendors,
        "warehouses": warehouses}


    # --------------------------------------------------
    # Converting date columns
    # --------------------------------------------------

    try:
        date_columns = {
            "sales": ["order_date"],
            "inventory": ["snapshot_date"],
            "products": ["launch_date", "discontinue_date"],
            "customers": ["onboarding_date"],
            "vendors": ["contract_start"],
            "warehouses": ["operating_since"]}

        date_conversion_errors = []

        for name, columns in date_columns.items():
            for column in columns:

                if column not in datasets[name].columns:
                    continue

                original_values = datasets[name][column]

                converted_dates = pd.to_datetime(
                    original_values,
                    errors="coerce",
                    format="mixed",
                    # dayfirst=True
                    )

                invalid_count = (original_values.notna() & converted_dates.isna()).sum()

                if invalid_count > 0:
                    date_conversion_errors.append({
                        "Dataset": name,
                        "Column": column,
                        "Invalid Dates": invalid_count})

                datasets[name][column] = converted_dates

        print("\nDate conversion completed.")

        if date_conversion_errors:
            print("\nDate conversion issues found:")
            print(pd.DataFrame(date_conversion_errors).to_string(index=False))
        else:
            print("No invalid dates found.")

    except Exception as e:
        print(f"\nDate conversion failed: {e}")
        raise

    print("\nDate Column Data Types:")

    for dataset_name, columns in date_columns.items():
        for column in columns:
            print(
                f"{dataset_name}.{column}: "
                f"{datasets[dataset_name][column].dtype}")

    print("\nDate Range Validation:")

    for name, columns in date_columns.items():
        for column in columns:
            dates = datasets[name][column].dropna()

            if not dates.empty:
                print(
                    f"{name}.{column}: "
                    f"{pd.Timestamp(dates.min()).date()} to "
                    f"{pd.Timestamp(dates.max()).date()}"
                )
            else:
                print(f"{name}.{column}: No valid dates")

    # --------------------------------------------------
    # Normalising product categories
    # --------------------------------------------------

    original_category = products["category"].copy()

    category_values_before = original_category.nunique()

    products["category"] = (
        products["category"]
        .str.strip()
        .str.lower()
        .str.replace(r"\s+", "_", regex=True))

    category_values_after = products["category"].nunique()

    category_rows_normalised = (
        original_category.notna() &
        original_category.ne(products["category"])).sum()

    print("\nProduct category normalisation completed.")
    print(f"Categories before: {category_values_before}")
    print(f"Categories after: {category_values_after}")
    print(f"Rows normalised: {category_rows_normalised}")

    # --------------------------------------------------
    # Normalising vendor categories
    # --------------------------------------------------

    original_category_focus = vendors["category_focus"].copy()

    category_values_before = original_category_focus.nunique()

    vendors["category_focus"] = (
        vendors["category_focus"]
        .str.strip()
        .str.lower()
        .str.replace(r"\s+", "_", regex=True)
    )

    category_values_after = vendors["category_focus"].nunique()

    category_rows_normalised = (
        original_category_focus.notna() &
        original_category_focus.ne(vendors["category_focus"])
    ).sum()

    print("\nVendor category normalisation completed.")
    print(f"Categories before: {category_values_before}")
    print(f"Categories after: {category_values_after}")
    print(f"Rows normalised: {category_rows_normalised}")

    # --------------------------------------------------
    # Post-cleaning validation
    # --------------------------------------------------

    print("\nStarting post-cleaning validation")

    try:
        validation_results = []

        for name, df in datasets.items():

            validation_results.append({
                "Dataset": name,
                "Rows": len(df),
                "Columns": len(df.columns),
                "Duplicate Rows": df.duplicated().sum(),
                "Missing Values": df.isna().sum().sum()})

        validation_table = pd.DataFrame(validation_results)

        print("\nDataset validation:")
        print(validation_table.to_string(index=False))

        # Checking sales order-line duplicates
        print(
            "\nRemaining duplicate sales order lines:",
            sales.duplicated(subset=["order_line_id"]).sum())

        # Checking inventory composite-key duplicates
        print(
            "Remaining duplicate inventory keys:",
            inventory.duplicated(
                subset=["snapshot_date", "product_id", "warehouse_id"]).sum())

        # Checking remaining test records
        print(
            "Remaining P999 records:",
            (sales["product_id"] == "P999").sum())

        print(
            "Remaining C9999 records:",
            (sales["customer_id"] == "C9999").sum())

        # Checking inferred warehouse IDs
        print(
            "Inferred warehouse IDs:",
            sales["warehouse_id_inferred"].sum())

        print(
            "Missing sales warehouse IDs:",
            sales["warehouse_id"].isna().sum())

        # Checking negative inventory flags
        print(
            "Flagged negative inventory records:",
            inventory["on_hand_units_invalid"].sum())

        # Checking product brand imputation results
        print("\nUpdated product brands:")
        print(products[
            products["product_id"].isin(["P017", "P036"])
            ][["product_id", "brand"]].to_string(index=False))

    except Exception as e:
        print(f"\nPost-cleaning validation failed: {e}")
        raise


    # --------------------------------------------------
    # Referential integrity checks
    # --------------------------------------------------

    try:
        def check_unmatched_ids(source, source_column, master, master_column, label):

            source_ids = set(source[source_column].dropna())
            master_ids = set(master[master_column].dropna())

            unmatched = source_ids - master_ids

            print(f"\n{label}")
            print(f"Unmatched IDs: {len(unmatched)}")

            if unmatched:
                print(sorted(unmatched))

            return len(unmatched)


        unmatched_product_ids = check_unmatched_ids(
            sales, "product_id",
            products, "product_id",
            "Sales to Products")

        unmatched_customer_ids = check_unmatched_ids(
            sales, "customer_id",
            customers, "customer_id",
            "Sales to Customers")

        unmatched_sales_warehouse_ids = check_unmatched_ids(
            sales, "warehouse_id",
            warehouses, "warehouse_id",
            "Sales to Warehouses")

        unmatched_inventory_product_ids = check_unmatched_ids(
            inventory, "product_id",
            products, "product_id",
            "Inventory to Products")

        unmatched_inventory_warehouse_ids = check_unmatched_ids(
            inventory, "warehouse_id",
            warehouses, "warehouse_id",
            "Inventory to Warehouses")

        unmatched_vendor_ids = check_unmatched_ids(
            products, "vendor_id",
            vendors, "vendor_id",
            "Products to Vendors")

    except Exception as e:
        print(f"\nReferential integrity check failed: {e}")
        raise


    # --------------------------------------------------
    # Createing cleaning summary
    # --------------------------------------------------

    cleaning_summary = pd.DataFrame([
        ["Sales", "Duplicate records removed", sales_duplicates],
        ["Inventory", "Duplicate records removed", inventory_duplicates],
        ["Sales", "Test records removed", test_records_removed],
        ["Sales", "Warehouse IDs inferred", warehouse_ids_inferred],
        ["Sales", "Warehouse IDs still missing", warehouse_ids_still_missing],
        ["Products", "Brand values imputed", 2],
        ["Inventory", "Negative inventory records flagged", negative_inventory_count],
        ["Sales", "Remaining unmatched product IDs", unmatched_product_ids],
        ["Sales", "Remaining unmatched customer IDs", unmatched_customer_ids],
        ["Sales", "Remaining unmatched warehouse IDs", unmatched_sales_warehouse_ids],
        ["Inventory", "Remaining unmatched product IDs", unmatched_inventory_product_ids],
        ["Inventory", "Remaining unmatched warehouse IDs", unmatched_inventory_warehouse_ids],
        ["Products", "Remaining unmatched vendor IDs", unmatched_vendor_ids],
        ["Products", "Category rows normalised", category_rows_normalised],
    ], columns=["Dataset", "Operation", "Records"])


    # --------------------------------------------------
    # Exporting processed datasets
    # --------------------------------------------------

    try:
        for name, df in datasets.items():

            output_path = processed_folder / f"{name}.csv"

            df.to_csv(output_path, index=False)

            print(f"\nSaved: {output_path}")

        summary_path = processed_folder / "cleaning_summary.csv"

        cleaning_summary.to_csv(summary_path, index=False)

        print(f"\nCleaning summary saved: {summary_path}")

    except Exception as e:
        print(f"\nError exporting processed datasets: {e}")
        raise


    print(f"Processed folder: {processed_folder}")

    for name, df in datasets.items():
        print(f"{name}: {len(df)} rows")


if __name__ == "__main__":
    main()