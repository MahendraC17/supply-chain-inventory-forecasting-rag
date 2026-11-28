"""
Load imp forecasting datasets from pgsql into Pandas
"""

import importlib
import pandas as pd
from src.db.database import create_database_engine
sql_loader = importlib.import_module("src.forecasting.01_sql_loader")


def load_forecasting_data():
    """Executing registered queries and return their results"""

    engine = create_database_engine()

    try:
        forecasting_data = {}

        with engine.connect() as connection:

            for dataset_name in sql_loader.FORECASTING_QUERIES:

                query = sql_loader.get_query(dataset_name)

                dataframe = pd.read_sql_query(query, connection)

                forecasting_data[dataset_name] = dataframe

                print(f"Loaded {dataset_name}: {len(dataframe)} rows")

        return forecasting_data

    finally:
        engine.dispose()


def main():
    """Loading and display forecasting dataset info"""

    forecasting_data = load_forecasting_data()

    print("\nForecasting Data Overview")

    for dataset_name, dataframe in forecasting_data.items():

        print(f"\nDataset: {dataset_name}")
        print(f"Rows: {len(dataframe)}")
        print(f"Columns: {list(dataframe.columns)}")

if __name__ == "__main__":
    main()
