
"""
Evaluatingforecasting models using WAPE and forecast bias.
"""
import importlib
import numpy as np
import pandas as pd
data_loader = importlib.import_module("src.forecasting.02_data_loader")
backtesting = importlib.import_module("src.forecasting.06_backtesting")


# Model configuration

MODEL_COLUMNS = {
    "Naive": "naive_forecast",
    "Moving Average": "moving_average_4_forecast",
    "Seasonal Naive": "seasonal_naive_forecast",
    "XGBoost": "xgboost_forecast"}


# Evaluation metrics

def calculate_metrics(dataframe, prediction_column):
    """Calculate WAPE and bias for a forecasting model."""

    valid_data = dataframe[
        dataframe["actual_units"].notna() &
        dataframe[prediction_column].notna()
    ]

    if valid_data.empty:
        return {
            "predictions": 0,
            "WAPE (%)": np.nan,
            "Bias (%)": np.nan
        }

    actual = valid_data["actual_units"]
    predicted = valid_data[prediction_column]

    total_actual = actual.sum()

    if total_actual == 0:
        wape = np.nan
        bias = np.nan

    else:
        wape = (
            (actual - predicted).abs().sum()
            / total_actual
        ) * 100

        bias = (
            (predicted - actual).sum()
            / total_actual
        ) * 100

    return {
        "predictions": len(valid_data),
        "WAPE (%)": round(wape, 2),
        "Bias (%)": round(bias, 2)
    }


# Overall model evaluation
def evaluate_overall(results):
    """Evaluate overall performance of all forecasting models."""

    rows = []

    for model_name, prediction_column in MODEL_COLUMNS.items():

        metrics = calculate_metrics(
            results,
            prediction_column
        )

        rows.append({
            "Model": model_name,
            **metrics
        })

    return pd.DataFrame(rows)


# Evaluation by forecast horizon

def evaluate_by_horizon(results):
    """Evaluate model performance at each forecast horizon."""

    rows = []

    for horizon in sorted(results["horizon"].unique()):

        horizon_data = results[
            results["horizon"] == horizon
        ]

        for model_name, prediction_column in MODEL_COLUMNS.items():

            metrics = calculate_metrics(
                horizon_data,
                prediction_column
            )

            rows.append({
                "Horizon": horizon,
                "Model": model_name,
                **metrics
            })

    return pd.DataFrame(rows)


# Evaluation by backtesting fold

def evaluate_by_fold(results):
    """Evaluate model performance across backtesting folds."""

    rows = []

    for fold_id in sorted(results["fold_id"].unique()):

        fold_data = results[
            results["fold_id"] == fold_id
        ]

        for model_name, prediction_column in MODEL_COLUMNS.items():

            metrics = calculate_metrics(
                fold_data,
                prediction_column
            )

            rows.append({
                "Fold": fold_id,
                "Model": model_name,
                **metrics
            })

    return pd.DataFrame(rows)


def main():
    """Run backtesting and evaluate forecasting performance."""

    data = data_loader.load_forecasting_data()

    results = backtesting.combine_backtesting_results(data)

    overall_results = evaluate_overall(results)

    horizon_results = evaluate_by_horizon(results)

    fold_results = evaluate_by_fold(results)

    print("\nOVERALL MODEL PERFORMANCE")
    print("-" * 60)

    print(
        overall_results
        .sort_values("WAPE (%)")
        .to_string(index=False)
    )

    print("\nPERFORMANCE BY FORECAST HORIZON")
    print("-" * 60)

    print(
        horizon_results
        .sort_values(["Horizon", "WAPE (%)"])
        .to_string(index=False)
    )

    print("\nPERFORMANCE BY BACKTESTING FOLD")
    print("-" * 60)

    print(
        fold_results
        .sort_values(["Fold", "WAPE (%)"])
        .to_string(index=False)
    )

    print("\nModel evaluation completed.")


if __name__ == "__main__":
    main()
