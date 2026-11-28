
"""
Combining historical forecasts with actual demand for backtesting.
"""
import importlib
import pandas as pd
data_loader = importlib.import_module("src.forecasting.02_data_loader")
baseline_models = importlib.import_module("src.forecasting.04_baseline_models")
model_training = importlib.import_module("src.forecasting.05_model_training")


MODEL_COLUMNS = [
    "naive_forecast",
    "moving_average_4_forecast",
    "seasonal_naive_forecast",
    "xgboost_forecast"]


def combine_backtesting_results(data):
    """Combine model predictions with actual historical demand."""

    # Generate baseline forecasts
    baseline_forecasts = (
        baseline_models.generate_baseline_forecasts(data)
    )

    # Generate XGBoost forecasts
    xgboost_forecasts = (
        model_training.generate_xgboost_forecasts(data)
    )

    # Combine model predictions
    forecasts = baseline_forecasts.merge(
        xgboost_forecasts[
            [
                "fold_id",
                "product_id",
                "forecast_week",
                "xgboost_forecast"
            ]
        ],
        on=["fold_id", "product_id", "forecast_week"],
        how="left",
        validate="one_to_one"
    )

    # Retrieve actual historical demand
    actuals = data["weekly_sales"][
        ["week_start", "product_id", "shipped_units"]
    ].copy()

    actuals["week_start"] = pd.to_datetime(
        actuals["week_start"]
    )

    actuals = actuals.rename(
        columns={
            "week_start": "forecast_week",
            "shipped_units": "actual_units"
        }
    )

    # Match predictions with actual demand
    results = forecasts.merge(
        actuals,
        on=["product_id", "forecast_week"],
        how="left",
        validate="many_to_one"
    )

    # Calculate forecast errors
    for model_column in MODEL_COLUMNS:

        results[f"{model_column}_error"] = (
            results[model_column] - results["actual_units"]
        )

        results[f"{model_column}_absolute_error"] = (
            results[f"{model_column}_error"].abs()
        )

    return results


def main():
    """Run backtesting and return the combined results."""

    data = data_loader.load_forecasting_data()

    results = combine_backtesting_results(data)

    print("\nBacktesting completed.")
    print(f"Total records: {len(results)}")
    print(f"Folds: {results['fold_id'].nunique()}")
    print(f"Products: {results['product_id'].nunique()}")

    print("\nAvailable predictions:")

    for model_column in MODEL_COLUMNS:
        print(
            f"{model_column}: "
            f"{results[model_column].notna().sum()}"
        )


if __name__ == "__main__":
    main()
