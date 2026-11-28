
"""
Generate SHAP explanations for selected SKU forecasts.
Uses the saved final XGBoost model and actual recursive features.
"""

import importlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from xgboost import DMatrix


data_loader = importlib.import_module(
    "src.forecasting.02_data_loader"
)

forecast_generator = importlib.import_module(
    "src.forecasting.09_generate_final_forecasts"
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

OUTPUT_DIRECTORY = PROJECT_ROOT / "data" / "processed"

TARGET_PRODUCTS = [
    "P001",
    "P004",
    "P005",
    "P016",
    "P022",
    "P027"
]


def generate_shap_explanations(
    model,
    feature_columns,
    historical,
    future,
    product_features
):
    """Generate SHAP contributions using the actual forecast inputs."""

    demand_history, stockout_history = (
        forecast_generator.initialise_histories(historical)
    )

    cold_start_products = (
        forecast_generator.initialise_cold_start_products(
            historical,
            product_features,
            demand_history
        )
    )

    product_lookup = (
        product_features.set_index("product_id")[
            forecast_generator.model_training.CATEGORICAL_FEATURES + [
                "unit_cost_inr",
                "mrp_inr",
                "weight_kg"
            ]
        ].to_dict("index")
    )

    contributions = []

    forecast_weeks = sorted(future["week_start"].unique())

    booster = model.get_booster()

    for forecast_week in forecast_weeks:

        weekly_calendar = future[
            future["week_start"] == forecast_week
        ]

        for _, future_row in weekly_calendar.iterrows():

            product_id = future_row["product_id"]

            active_days = int(
                future_row["active_days_in_week"]
            )

            is_active = bool(future_row["is_active"])

            prediction = 0.0

            if is_active and active_days > 0:

                future_df = forecast_generator.prepare_model_input(
                    future_row=future_row,
                    product_id=product_id,
                    demand_history=demand_history,
                    stockout_history=stockout_history,
                    product_lookup=product_lookup,
                    feature_columns=feature_columns
                )

                prediction = float(
                    model.predict(future_df)[0]
                )

                prediction = max(0.0, prediction)

                if product_id in TARGET_PRODUCTS:

                    shap_values = booster.predict(
                        DMatrix(future_df),
                        pred_contribs=True
                    )[0]

                    base_value = float(shap_values[-1])

                    for feature, contribution in zip(
                        feature_columns,
                        shap_values[:-1]
                    ):

                        contributions.append({
                            "product_id": product_id,
                            "week_start": pd.Timestamp(
                                forecast_week
                            ),
                            "forecast_units": prediction,
                            "base_value": base_value,
                            "feature": feature,
                            "shap_value": float(contribution)
                        })

            # Preserve the original recursive forecasting behaviour.
            demand_history[product_id][
                pd.Timestamp(forecast_week)
            ] = prediction

        print(
            f"Processed SHAP week: "
            f"{pd.Timestamp(forecast_week).date()}"
        )

    return pd.DataFrame(contributions)


def save_shap_results(contributions):

    if contributions.empty:
        raise ValueError("No SHAP contributions generated.")

    OUTPUT_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    detail_path = (
        OUTPUT_DIRECTORY / "shap_sku_week_contributions.csv"
    )

    summary_path = (
        OUTPUT_DIRECTORY / "shap_sku_summary.csv"
    )

    top_features_path = (
        OUTPUT_DIRECTORY / "shap_top_features.csv"
    )

    # Detailed feature contributions.
    contributions.to_csv(
        detail_path,
        index=False
    )

    # Average contribution and average absolute contribution
    # across the eight forecast weeks for each SKU.
    summary = (
        contributions.groupby(
            ["product_id", "feature"]
        )["shap_value"]
        .agg(
            mean_contribution="mean",
            mean_absolute_contribution=lambda values: (
                values.abs().mean()
            )
        )
        .reset_index()
    )

    summary.to_csv(
        summary_path,
        index=False
    )

    # Top ten features by average absolute contribution.
    top_features = (
        summary.sort_values(
            ["product_id", "mean_absolute_contribution"],
            ascending=[True, False]
        )
        .groupby("product_id")
        .head(10)
    )

    top_features.to_csv(
        top_features_path,
        index=False
    )

    print("\nSHAP ANALYSIS COMPLETED")
    print("--------------------------------")
    print(f"Detailed results: {detail_path}")
    print(f"SKU summaries: {summary_path}")
    print(f"Top features: {top_features_path}")


def main():

    print("Loading final model...")

    model, feature_columns = (
        forecast_generator.load_final_model()
    )

    print("Loading forecasting data...")

    data = data_loader.load_forecasting_data()

    print("Preparing forecasting datasets...")

    historical, future = (
        forecast_generator.prepare_forecast_inputs(data)
    )

    print("Generating SHAP contributions...")

    contributions = generate_shap_explanations(
        model=model,
        feature_columns=feature_columns,
        historical=historical,
        future=future,
        product_features=data["product_features"]
    )

    save_shap_results(contributions)


if __name__ == "__main__":
    main()
