"""
Prepare historical and future datasets for demand forecasting.
"""

import importlib
import numpy as np
import pandas as pd
data_loader = importlib.import_module("src.forecasting.02_data_loader")


def create_calendar_features(dataframe):
    """Create calendar and promotion-related features."""

    dataframe = dataframe.copy()

    dataframe["week_start"] = pd.to_datetime(dataframe["week_start"])

    # Promotion indicator
    dataframe["is_promotion_week"] = (dataframe["promo_days"] > 0).astype(int)

    dataframe["promo_intensity"] = (dataframe["promo_days"] / 7)

    # Cyclical month 
    dataframe["month_sin"] = np.sin(2 * np.pi * dataframe["month"] / 12)

    dataframe["month_cos"] = np.cos(2 * np.pi * dataframe["month"] / 12)

    # Cyclical week of year 
    dataframe["week_sin"] = np.sin(2 * np.pi * dataframe["week_of_year"] / 52)

    dataframe["week_cos"] = np.cos(2 * np.pi * dataframe["week_of_year"] / 52)

    return dataframe


def prepare_historical_features(data):
    """Prepare historical features and forecasting target."""

    historical = data["forecast_features"].copy()

    lifecycle = data["forecasting_history"][["week_start", "product_id", "partial_lifecycle_week"]].copy()

    historical["week_start"] = pd.to_datetime(historical["week_start"])

    lifecycle["week_start"] = pd.to_datetime(lifecycle["week_start"])

    # partial lifecycle info
    historical = historical.merge(lifecycle, on=["week_start", "product_id"],how="left", validate="one_to_one")

    # Forecasting target
    historical["target_units"] = historical["shipped_units"]

    historical = create_calendar_features(historical)

    return historical


def prepare_future_features(data):
    """Prepare future calendar features for forecasting."""

    future = data["future_forecast_calendar"].copy()

    future = create_calendar_features(future)

    return future


def prepare_forecasting_datasets(data):
    """Prepare historical and future modelling datasets."""

    historical = prepare_historical_features(data)

    future = prepare_future_features(data)

    return {
        "historical_features": historical,
        "future_features": future,
        "backtest_origins": data["backtest_origins"].copy()}


def main():
    """Load data and prepare forecasting features."""

    print("Loading forecasting datasets...")

    data = data_loader.load_forecasting_data()

    print("\nPreparing historical and future features...")

    forecasting_data = prepare_forecasting_datasets(data)

    historical = forecasting_data["historical_features"]
    future = forecasting_data["future_features"]

    print("\nFEATURE ENGINEERING SUMMARY")
    print("-" * 50)

    print(f"Historical records: {len(historical)}")
    print(f"Historical products: {historical['product_id'].nunique()}")
    print(f"Historical features: {len(historical.columns)}")

    print(f"\nFuture records: {len(future)}")
    print(f"Future products: {future['product_id'].nunique()}")
    print(f"Future weeks: {future['week_start'].nunique()}")
    print(f"Future features: {len(future.columns)}")

    print("\nHistorical feature columns:")
    print(list(historical.columns))

    print("\nFuture feature columns:")
    print(list(future.columns))

    print("\nFeature engineering completed.")


if __name__ == "__main__":
    main()
