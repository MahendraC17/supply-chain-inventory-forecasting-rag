from pathlib import Path
import pandas as pd
from src.db.database import create_database_engine


def load_csv(connection, file_path, schema, raw=False):
    """Read a CSV file and load it into an existing database table."""

    if raw:
        df = pd.read_csv(file_path, dtype=str, keep_default_na=False)

    else:
        df = pd.read_csv(file_path)

        # Converting date columns to Python date objects
        date_columns = {
            "sales": ["order_date"],
            "inventory": ["snapshot_date"],
            "products": ["launch_date", "discontinue_date"],
            "customers": ["onboarding_date"],
            "vendors": ["contract_start"],
            "warehouses": ["operating_since"]}

        for column in date_columns.get(file_path.stem, []):
            df[column] = pd.to_datetime(df[column], errors="raise" ).dt.date

    table_name = file_path.stem

    df.to_sql(
        name=table_name,
        con=connection,
        schema=schema,
        if_exists="append",
        index=False,
        chunksize=5000)

    print(f"Loaded {schema}.{table_name}: {len(df):,} records")



def main():

    project_root = Path(__file__).resolve().parents[1]

    raw_folder = project_root / "data" / "raw"
    processed_folder = project_root / "data" / "processed"

    raw_datasets = [
        "sales.csv",
        "inventory.csv",
        "products.csv",
        "customers.csv",
        "vendors.csv",
        "warehouses.csv"]

    # Parent tables first
    cleaned_datasets = [
        "vendors.csv",
        "customers.csv",
        "warehouses.csv",
        "products.csv",
        "inventory.csv",
        "sales.csv"]

    engine = create_database_engine()

    try:
        print("\nSTARTING DATA INGESTION")

        with engine.begin() as connection:

            # Clear existing records
            print("\nCLEARING EXISTING DATA")

            connection.exec_driver_sql("""
                TRUNCATE TABLE
                    raw.sales,
                    raw.inventory,
                    raw.products,
                    raw.customers,
                    raw.vendors,
                    raw.warehouses""")

            connection.exec_driver_sql("""
                TRUNCATE TABLE
                    cleaned.reorder_recommendation,
                    cleaned.forecast_output,
                    cleaned.sales,
                    cleaned.inventory,
                    cleaned.products,
                    cleaned.customers,
                    cleaned.vendors,
                    cleaned.warehouses""")

            print("\nLOADING RAW DATA")

            for file_name in raw_datasets:
                load_csv(connection, raw_folder / file_name, "raw", raw=True)

            print("\nLOADING CLEANED DATA")

            for file_name in cleaned_datasets:
                load_csv(connection, processed_folder / file_name, "cleaned")

        print("\nData ingestion completed successfully.")

    except Exception as error:
        print(f"\nData ingestion failed: {error}")
        print("Database transaction rolled back.")
        raise

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
