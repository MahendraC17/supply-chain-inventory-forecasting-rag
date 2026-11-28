"""
Preparing historical and future datasets for demand forecasting
"""

import importlib
import numpy as np
import pandas as pd
data_loader = importlib.import_module("src.forecasting.02_data_loader")


def create_calendar_features(dataframe):
    """Creating calendar and promotion features"""

    dataframe = dataframe.copy()

    dataframe["week_start"] = pd.to_datetime(dataframe["week_start"])

    # Deriving calendar information from week_start
    dataframe["month"] = dataframe["week_start"].dt.month

    dataframe["week_of_year"] = (dataframe["week_start"].dt.isocalendar().week.astype(int))

    # Promotion features
    dataframe["is_promotion_week"] = (dataframe["promo_days"] > 0 ).astype(int)

    dataframe["promo_intensity"] = dataframe["promo_days"] / 7

    # Cyclical month features
    dataframe["month_sin"] = np.sin(2 * np.pi * dataframe["month"] / 12)

    dataframe["month_cos"] = np.cos(2 * np.pi * dataframe["month"] / 12)

    # Cyclical week-of-year features
    dataframe["week_sin"] = np.sin(2 * np.pi * dataframe["week_of_year"] / 52)

    dataframe["week_cos"] = np.cos(2 * np.pi * dataframe["week_of_year"] / 52)

    return dataframe


def create_demand_features(dataframe):
    """Creating demand momentum and volatility features."""

    dataframe = dataframe.copy()

    dataframe = dataframe.sort_values(["product_id", "week_start"]).reset_index(drop=True)

    grouped_demand = dataframe.groupby("product_id")["shipped_units"]

    previous_demand = grouped_demand.shift(1)

    dataframe["lag_1"] = previous_demand

    dataframe["lag_4"] = grouped_demand.shift(4)

    dataframe["lag_52"] = grouped_demand.shift(52)

    # Rolling demand averages
    for window in [2, 4, 6, 8, 13]:
        dataframe[f"rolling_avg_{window}"] = (
            dataframe.groupby("product_id")["shipped_units"]
            .transform(
                lambda series: series.shift(1).rolling(
                    window=window,
                    min_periods=window).mean()))

    # Demand change over the previous four weeks
    dataframe["demand_change_4w"] = (
        dataframe["rolling_avg_4"]
        - dataframe.groupby("product_id")["shipped_units"].transform(
            lambda series: series.shift(5).rolling(
                window=4,
                min_periods=4
            ).mean()))

    # Demand growth over the previous four weeks
    previous_avg_4 = dataframe.groupby("product_id")[
        "shipped_units"
    ].transform(
        lambda series: series.shift(5).rolling(
            window=4,
            min_periods=4
        ).mean()
    )

    dataframe["demand_growth_4w"] = (
        dataframe["demand_change_4w"]
        / previous_avg_4.replace(0, np.nan)
    )

    # Demand change over the previous eight weeks
    previous_avg_8 = dataframe.groupby("product_id")[
        "shipped_units"
    ].transform(
        lambda series: series.shift(9).rolling(
            window=8,
            min_periods=8
        ).mean()
    )

    dataframe["demand_change_8w"] = (
        dataframe["rolling_avg_8"] - previous_avg_8
    )

    # Demand growth over the previous eight weeks
    dataframe["demand_growth_8w"] = (
        dataframe["demand_change_8w"]
        / previous_avg_8.replace(0, np.nan)
    )

    # Demand volatility
    for window in [4, 8]:
        dataframe[f"demand_volatility_{window}w"] = (
            dataframe.groupby("product_id")["shipped_units"]
            .transform(
                lambda series: series.shift(1).rolling(
                    window=window,
                    min_periods=window
                ).std()
            )
        )

    return dataframe


def create_stockout_features(dataframe):
    """Create rolling stockout exposure features."""

    dataframe = dataframe.copy()

    grouped = dataframe.groupby("product_id")

    for window in [4, 8, 13]:

        # Stockout days from previous weeks only
        rolling_stockout_days = grouped["stockout_days"].transform(
            lambda series: series.shift(1).rolling(
                window=window,
                min_periods=window
            ).sum()
        )

        # Proportion of days with stockout exposure
        dataframe[f"stockout_rate_{window}w"] = (
            rolling_stockout_days / (window * 7)
        )

    # Number of stockout weeks in the previous eight weeks
    dataframe["stockout_weeks_8w"] = (
        grouped["stockout_flag"].transform(
            lambda series: series.shift(1).rolling(
                window=8,
                min_periods=8
            ).sum()
        )
    )

    return dataframe


def add_product_attributes(dataframe, product_features):
    """Merge static product attributes into a forecasting dataset."""

    return dataframe.merge(
        product_features,
        on="product_id",
        how="left",
        validate="many_to_one"
    )



def prepare_historical_features(data):
    """Prepare historical demand, momentum and stockout features."""

    historical = data["forecasting_history"].copy()

    historical["week_start"] = pd.to_datetime(
        historical["week_start"]
    )

    historical = historical.sort_values(
        ["product_id", "week_start"]
    ).reset_index(drop=True)

    # Forecasting target
    historical["target_units"] = historical["shipped_units"]

    # Product age in weeks
    historical["product_age_weeks"] = (
        (historical["week_start"] - pd.to_datetime(historical["launch_date"]))
        .dt.days // 7
    )

    # Calendar and promotion features
    historical = create_calendar_features(historical)

    # Demand momentum and volatility
    historical = create_demand_features(historical)

    # Historical stockout exposure
    historical = create_stockout_features(historical)

    # Product attributes
    historical = add_product_attributes(
        historical,
        data["product_features"]
    )

    return historical


def prepare_future_features(data):
    """Prepare future calendar, promotion and lifecycle features."""

    future = data["future_forecast_calendar"].copy()

    future["week_start"] = pd.to_datetime(
        future["week_start"]
    )

    future = create_calendar_features(future)

    # Retain future promotion metadata from the SQL calendar.
    # These values are not calculated from historical sales.
    future = add_product_attributes(
        future,
        data["product_features"]
    )

    return future


def prepare_forecasting_datasets(data):
    """Prepare historical and future modelling datasets."""

    historical = prepare_historical_features(data)

    future = prepare_future_features(data)

    return {
        "historical_features": historical,
        "future_features": future,
        "backtest_origins": data["backtest_origins"].copy()
    }


def main():
    """Load source data and prepare forecasting datasets."""

    data = data_loader.load_forecasting_data()

    forecasting_data = prepare_forecasting_datasets(data)

    historical = forecasting_data["historical_features"]
    future = forecasting_data["future_features"]

    print("Feature engineering completed.")
    print(f"Historical records: {len(historical)}")
    print(f"Future records: {len(future)}")


if __name__ == "__main__":
    main()
