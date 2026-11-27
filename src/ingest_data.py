
from pathlib import Path
import pandas as pd
from sqlalchemy import text
from src.database import create_database_engine


def load_csv(file_path, schema, engine, raw=False):
    """ reading and loading both raw and procssed data"""

    # Read raw data
    if raw:
        df = pd.read_csv(file_path, dtype=str, keep_default_na=False)
    # Read procssed data
    else:
        df = pd.read_csv(file_path)

    # Load data into PostgreSQL
    table_name = file_path.stem

    df.to_sql(name=table_name, con=engine, schema=schema, if_exists="replace", index=False)

    print(f"Loaded {schema}.{table_name}: {len(df)} records")


def main():
    project_root = Path(__file__).resolve().parents[1]

    raw_folder = project_root / "data" / "raw"
    processed_folder = project_root / "data" / "processed"

    engine = create_database_engine()

    datasets = [
        "sales.csv",
        "inventory.csv",
        "products.csv",
        "customers.csv",
        "vendors.csv",
        "warehouses.csv"]

    try:
        # Load raw datasets
        print("\nLOADING RAW DATA")

        for file_name in datasets:
            file_path = raw_folder / file_name

            load_csv(file_path, "raw", engine, raw=True)

        # Load processed datasets
        print("\nLOADING CLEANED DATA")

        for file_name in datasets:
            file_path = processed_folder / file_name

            load_csv(file_path, "cleaned", engine)

        # Load cleaning summary
        print("\nLOADING CLEANING SUMMARY")

        load_csv(processed_folder / "cleaning_summary.csv", "cleaned", engine)

        print("\nData ingestion completed successfully.")

    except Exception as error:
        print(f"\nData ingestion failed: {error}")
        raise

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
