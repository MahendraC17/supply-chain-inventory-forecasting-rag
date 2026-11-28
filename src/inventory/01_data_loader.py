
"""
Load inventory planning datasets from PostgreSQL and forecasting backtests.
"""

import importlib
import pandas as pd

from src.db.database import create_database_engine


def load_inventory_data():
    """
    Load all datasets required for inventory recommendations.
    """

    engine = create_database_engine()

    try:
        inventory_data = {}

        queries = {
            "forecasts": """
                SELECT
                    product_id,
                    week_start,
                    forecast_units
                FROM cleaned.forecast_output
                ORDER BY product_id, week_start;
            """,

            "inventory": """
                SELECT
                    snapshot_date,
                    product_id,
                    warehouse_id,
                    on_hand_units,
                    on_order_units,
                    reorder_point,
                    safety_stock,
                    stockout_days,
                    on_hand_units_invalid
                FROM cleaned.inventory
                WHERE snapshot_date = (
                    SELECT MAX(snapshot_date)
                    FROM cleaned.inventory
                );
            """,

            "products": """
                SELECT
                    product_id,
                    product_name,
                    category,
                    brand,
                    vendor_id,
                    unit_cost_inr,
                    mrp_inr,
                    launch_date,
                    discontinue_date,
                    lifecycle_status
                FROM cleaned.products;
            """,

            "vendors": """
                SELECT
                    vendor_id,
                    contracted_lead_time_days,
                    avg_actual_lead_time_2025,
                    min_order_qty
                FROM cleaned.vendors;
            """,

            "warehouses": """
                SELECT
                    warehouse_id,
                    warehouse_name,
                    capacity_units,
                    holding_cost_pct_annual
                FROM cleaned.warehouses;
            """,

            "warehouse_allocation": """
                SELECT
                    product_id,
                    warehouse_id,
                    SUM(quantity) AS shipped_units
                FROM cleaned.sales
                WHERE order_date BETWEEN '2025-01-01' AND '2025-12-28'
                    AND order_status IN ('Delivered', 'Returned')
                GROUP BY product_id, warehouse_id
                ORDER BY product_id, warehouse_id;
            """,

            "weekly_sales": """
                SELECT *
                FROM cleaned.vw_weekly_sku_sales;
            """,
        }

        with engine.connect() as connection:

            for dataset_name, query in queries.items():

                dataframe = pd.read_sql_query(query, connection)

                inventory_data[dataset_name] = dataframe

                print(
                    f"Loaded {dataset_name}: "
                    f"{len(dataframe)} rows"
                )

    finally:
        engine.dispose()

    return inventory_data


def load_backtesting_errors():
    """
    Generate XGBoost backtesting results using the existing
    forecasting pipeline.
    """

    data_loader = importlib.import_module(
        "src.forecasting.02_data_loader"
    )

    backtesting = importlib.import_module(
        "src.forecasting.06_backtesting"
    )

    forecasting_data = data_loader.load_forecasting_data()

    backtesting_results = backtesting.combine_backtesting_results(
        forecasting_data
    )

    errors = backtesting_results[
        [
            "fold_id",
            "product_id",
            "forecast_week",
            "horizon",
            "actual_units",
            "xgboost_forecast",
            "xgboost_forecast_error"
        ]
    ].copy()

    errors = errors.dropna(
        subset=["actual_units", "xgboost_forecast_error"]
    )

    print(f"Loaded XGBoost backtesting errors: {len(errors)} rows")

    return errors


def prepare_inventory_data():
    """
    Load inventory datasets and backtesting errors.
    """

    inventory_data = load_inventory_data()

    inventory_data["backtesting_errors"] = load_backtesting_errors()

    return inventory_data


def main():

    inventory_data = prepare_inventory_data()

    print("\nInventory Data Validation")

    for dataset_name, dataframe in inventory_data.items():

        print(f"\nDataset: {dataset_name}")
        print(f"Rows: {len(dataframe)}")
        print(f"Columns: {list(dataframe.columns)}")

    print("\nInventory data loading completed.")


if __name__ == "__main__":
    main()
