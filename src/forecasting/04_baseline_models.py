
"""
Generate baseline demand forecasts for historical backtesting.
"""

import importlib
import pandas as pd
data_loader = importlib.import_module("src.forecasting.02_data_loader")

FORECAST_HORIZON = 8
SEASONAL_LAG_DAYS = 364


def generate_baseline_forecasts(data):
    """Generate baseline forecasts for every backtesting origin."""

    history = data["forecasting_history"].copy()
    all_products = data["weekly_sales"]["product_id"].unique()
    origins = data["backtest_origins"].copy()

    history["week_start"] = pd.to_datetime(history["week_start"])
    origins["training_cutoff"] = pd.to_datetime(
        origins["training_cutoff"]
    )

    history["shipped_units"] = pd.to_numeric(
        history["shipped_units"],
        errors="coerce"
    )

    forecasts = []

    # Product lifecycle information
    product_lifecycle = (
        history.groupby("product_id")
        .agg(
            launch_date=("launch_date", "min"),
            discontinue_date=("discontinue_date", "max")
        )
        .to_dict("index")
    )

    for product_id in product_lifecycle:
        discontinue_date = product_lifecycle[product_id]["discontinue_date"]

        if pd.notna(discontinue_date):
            product_lifecycle[product_id]["discontinue_date"] = (
                pd.Timestamp(discontinue_date)
            )

    for _, origin in origins.iterrows():

        fold_id = origin["fold_id"]
        training_cutoff = origin["training_cutoff"]

        # Only use observations available at this cutoff
        training_data = history[
            history["week_start"] <= training_cutoff
        ].copy()

        if training_data.empty:
            raise ValueError(
                f"No historical data available for fold {fold_id}"
            )

        # First forecast week follows the latest available training week
        last_training_week = training_data["week_start"].max()

        forecast_weeks = pd.date_range(
            start=last_training_week + pd.Timedelta(days=7),
            periods=FORECAST_HORIZON,
            freq="W-MON"
        )

        for product_id in all_products:

            product_history = training_data[
                training_data["product_id"] == product_id
            ].sort_values("week_start")

            lifecycle = product_lifecycle.get(product_id, {})

            discontinue_date = lifecycle.get("discontinue_date")

            # Calculate the three baseline forecasts
            if product_history.empty:

                naive_forecast = float("nan")
                moving_average_forecast = float("nan")
                seasonal_forecasts = [float("nan")] * FORECAST_HORIZON
                seasonal_sources = ["no_history"] * FORECAST_HORIZON

            else:

                demand = product_history["shipped_units"]

                naive_forecast = demand.iloc[-1]

                moving_average_forecast = demand.tail(4).mean()

                # Historical demand indexed by week
                seasonal_history = product_history.set_index(
                    "week_start"
                )["shipped_units"]

                seasonal_forecasts = []
                seasonal_sources = []

                for forecast_week in forecast_weeks:

                    seasonal_reference_week = (
                        forecast_week -
                        pd.Timedelta(days=SEASONAL_LAG_DAYS)
                    )

                    if seasonal_reference_week in seasonal_history.index:

                        seasonal_forecasts.append(
                            seasonal_history.loc[seasonal_reference_week]
                        )

                        seasonal_sources.append("seasonal_naive")

                    else:

                        seasonal_forecasts.append(
                            moving_average_forecast
                        )

                        seasonal_sources.append("moving_average_fallback")

            for index, forecast_week in enumerate(forecast_weeks):

                # A product already discontinued at the training cutoff
                # should not receive a future demand forecast.
                if (
                    pd.notna(discontinue_date)
                    and discontinue_date <= training_cutoff
                ):
                    naive = 0
                    moving_average = 0
                    seasonal = 0
                    seasonal_source = "discontinued"

                else:
                    naive = naive_forecast
                    moving_average = moving_average_forecast
                    seasonal = seasonal_forecasts[index]
                    seasonal_source = seasonal_sources[index]

                forecasts.append({
                    "fold_id": fold_id,
                    "training_cutoff": training_cutoff,
                    "product_id": product_id,
                    "forecast_week": forecast_week,
                    "horizon": index + 1,
                    "naive_forecast": naive,
                    "moving_average_4_forecast": moving_average,
                    "seasonal_naive_forecast": seasonal,
                    "seasonal_naive_source": seasonal_source
                })

    forecast_df = pd.DataFrame(forecasts)

    forecast_columns = [
        "naive_forecast",
        "moving_average_4_forecast",
        "seasonal_naive_forecast"
    ]

    # Demand forecasts cannot be negative
    forecast_df[forecast_columns] = forecast_df[
        forecast_columns
    ].clip(lower=0)

    return forecast_df


def main():
    """Load data and generate baseline forecasts."""

    print("Loading forecasting datasets...")

    data = data_loader.load_forecasting_data()

    print("\nGenerating baseline forecasts...")

    forecasts = generate_baseline_forecasts(data)

    print("\nBASELINE FORECAST SUMMARY")
    print("-" * 50)

    print(f"Total forecast records: {len(forecasts)}")
    print(f"Backtesting folds: {forecasts['fold_id'].nunique()}")
    print(f"Products: {forecasts['product_id'].nunique()}")
    print(f"Forecast weeks per fold: {forecasts['horizon'].nunique()}")

    print("\nForecasts by model:")

    for column in [
        "naive_forecast",
        "moving_average_4_forecast",
        "seasonal_naive_forecast"
    ]:
        print(
            f"{column}: "
            f"{forecasts[column].notna().sum()} predictions"
        )

    print("\nSeasonal naive fallback usage:")
    print(
        forecasts["seasonal_naive_source"]
        .value_counts()
        .to_string()
    )

    print("\nSample forecasts:")
    print(forecasts.head(10).to_string(index=False))

    print("\nBaseline forecasting completed.")


if __name__ == "__main__":
    main()
