
"""
Generate final eight-week demand forecasts for all 40 SKUs.
Uses the saved final XGBoost model and future forecast calendar.
"""

import json
import importlib
from pathlib import Path
import numpy as np
import pandas as pd
from xgboost import XGBRegressor
data_loader = importlib.import_module("src.forecasting.02_data_loader")
feature_engineering = importlib.import_module("src.forecasting.03_feature_engineering")
model_training = importlib.import_module("src.forecasting.05_model_training")


# Configs
TRAINING_CUTOFF = pd.Timestamp("2025-12-28")
MODEL_DIRECTORY = Path("models")
OUTPUT_DIRECTORY = Path("data/processed")
MODEL_PATH = MODEL_DIRECTORY / "xgboost_final_model.json"
FEATURES_PATH = MODEL_DIRECTORY / "xgboost_feature_columns.json"
OUTPUT_PATH = OUTPUT_DIRECTORY / "final_forecasts.csv"
FORECAST_HORIZON = 8


def load_final_model():
    """Load the trained XGBoost model and its feature columns."""

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Final model not found: {MODEL_PATH}"
        )

    if not FEATURES_PATH.exists():
        raise FileNotFoundError(
            f"Feature columns not found: {FEATURES_PATH}"
        )

    model = XGBRegressor()
    model.load_model(str(MODEL_PATH))

    with open(FEATURES_PATH, "r", encoding="utf-8") as file:
        feature_columns = json.load(file)

    return model, feature_columns



def prepare_forecast_inputs(data):
    """Prepare historical and future datasets for final forecasting."""

    prepared = feature_engineering.prepare_forecasting_datasets(data)

    historical = prepared["historical_features"].copy()
    future = prepared["future_features"].copy()

    historical["week_start"] = pd.to_datetime(
        historical["week_start"]
    )

    future["week_start"] = pd.to_datetime(
        future["week_start"]
    )

    # Retain historical observations through the training cutoff.
    historical = historical[
        historical["week_start"] <= TRAINING_CUTOFF
    ].copy()

    # Sort datasets chronologically.
    historical = historical.sort_values(
        ["product_id", "week_start"]
    ).reset_index(drop=True)

    future = future.sort_values(
        ["week_start", "product_id"]
    ).reset_index(drop=True)

    if historical.empty or future.empty:
        raise ValueError(
            "Historical or future forecasting data is empty."
        )

    if future["week_start"].min() <= TRAINING_CUTOFF:
        raise ValueError(
            "Future calendar contains dates within the training period."
        )

    if future["week_start"].nunique() != FORECAST_HORIZON:
        raise ValueError(
            "Future calendar does not contain exactly eight weeks."
        )

    return historical, future


def initialise_histories(historical):
    """Build demand and stockout histories for each product."""

    demand_history = {}
    stockout_history = {}

    for product_id, group in historical.groupby("product_id"):

        demand_history[product_id] = {
            pd.Timestamp(row.week_start): float(row.shipped_units)
            for row in group.itertuples()
        }

        stockout_history[product_id] = {
            pd.Timestamp(row.week_start): {
                "stockout_days": float(row.stockout_days),
                "stockout_flag": float(row.stockout_flag)
            }
            for row in group.itertuples()
        }

    return demand_history, stockout_history



def initialise_cold_start_products(
    historical,
    product_features,
    demand_history
):
    """Use category median demand as historical context for new products."""

    cold_start_products = []

    product_categories = product_features.set_index(
        "product_id"
    )["category"].to_dict()

    historical_category_data = historical[
        historical["active_days_in_week"] > 0
    ].copy()

    category_weekly_demand = (
        historical_category_data.groupby(
            ["category", "week_start"]
        )["shipped_units"]
        .median()
    )

    for product_id in product_features["product_id"]:

        if product_id in demand_history:
            continue

        category = product_categories.get(product_id)

        if pd.isna(category):
            raise ValueError(
                f"Missing category for cold-start product {product_id}."
            )

        analogue_demand = category_weekly_demand.loc[
            category
        ]

        analogue_demand = analogue_demand[
            analogue_demand.index <= TRAINING_CUTOFF
        ].tail(13)

        if analogue_demand.empty:
            raise ValueError(
                f"No category demand history available for {product_id}."
            )

        demand_history[product_id] = {
            pd.Timestamp(week): float(units)
            for week, units in analogue_demand.items()
        }

        cold_start_products.append(product_id)

    return cold_start_products


def prepare_model_input(
    future_row,
    product_id,
    demand_history,
    stockout_history,
    product_lookup,
    feature_columns
):
    """Create a model input aligned with the final training features."""

    product_attributes = product_lookup.get(product_id)

    if product_attributes is None:
        raise ValueError(
            f"Product attributes missing for {product_id}."
        )

    future_features = model_training.create_future_feature_row(
        product_id=product_id,
        forecast_week=future_row["week_start"],
        promo_days=future_row["promo_days"],
        demand_history=demand_history[product_id],
        stockout_history=stockout_history.get(product_id, {}),
        launch_date=future_row["launch_date"],
        active_days_in_week=future_row["active_days_in_week"],
        product_attributes=product_attributes
    )

    future_df = pd.DataFrame([future_features])

    # Encode product identifier.
    product_dummies = pd.get_dummies(
        future_df["product_id"],
        prefix="product",
        dtype=int
    )

    # Encode categorical product attributes.
    categorical_dummies = pd.get_dummies(
        future_df[model_training.CATEGORICAL_FEATURES].fillna(
            "Unknown"
        ).astype(str),
        columns=model_training.CATEGORICAL_FEATURES,
        prefix=model_training.CATEGORICAL_FEATURES,
        dtype=int
    )

    future_df = pd.concat(
        [
            future_df.drop(
                columns=["product_id"]
                + model_training.CATEGORICAL_FEATURES
            ),
            product_dummies,
            categorical_dummies
        ],
        axis=1
    )

    # Match the exact training feature structure.
    future_df = future_df.reindex(
        columns=feature_columns,
        fill_value=0
    )

    future_df = future_df.replace(
        [np.inf, -np.inf],
        np.nan
    )

    return future_df



def generate_final_forecasts(
    model,
    feature_columns,
    historical,
    future,
    product_features
):
    """Generate recursive forecasts for all products and future weeks."""

    demand_history, stockout_history = initialise_histories(
        historical
    )

    cold_start_products = initialise_cold_start_products(
        historical=historical,
        product_features=product_features,
        demand_history=demand_history
    )

    product_lookup = (
        product_features.set_index("product_id")[
            model_training.CATEGORICAL_FEATURES + [
                "unit_cost_inr",
                "mrp_inr",
                "weight_kg"
            ]
        ].to_dict("index")
    )

    forecasts = []

    # Process one forecast week at a time.
    forecast_weeks = sorted(future["week_start"].unique())

    for forecast_week in forecast_weeks:

        weekly_calendar = future[
            future["week_start"] == forecast_week
        ]

        for _, future_row in weekly_calendar.iterrows():

            product_id = future_row["product_id"]

            # Respect product lifecycle constraints.
            active_days = int(
                future_row["active_days_in_week"]
            )

            is_active = bool(future_row["is_active"])

            if not is_active or active_days == 0:
                prediction = 0.0

            else:

                future_df = prepare_model_input(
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

            # Update demand history for recursive forecasting.
            demand_history[product_id][
                pd.Timestamp(forecast_week)
            ] = prediction

            forecasts.append({
                "product_id": product_id,
                "week_start": pd.Timestamp(forecast_week),
                "forecast_units": prediction,
                "promo_event": future_row["promo_event"],
                "promo_days": future_row["promo_days"],
                "guideline_uplift": future_row["guideline_uplift"],
                "is_active": is_active,
                "active_days_in_week": active_days,
                "cold_start_analogue": (
                    product_id in cold_start_products
                )
            })

        print(
            f"Completed forecast week: "
            f"{pd.Timestamp(forecast_week).date()}"
        )

    return pd.DataFrame(forecasts)

def validate_and_save_forecasts(forecasts):
    """Validate final forecast records and save the output."""

    expected_products = 40
    expected_weeks = 8
    expected_records = expected_products * expected_weeks

    if len(forecasts) != expected_records:
        raise ValueError(
            f"Expected {expected_records} records, "
            f"received {len(forecasts)}."
        )

    if forecasts["product_id"].nunique() != expected_products:
        raise ValueError("Expected exactly 40 products.")

    if forecasts["week_start"].nunique() != expected_weeks:
        raise ValueError("Expected exactly eight forecast weeks.")

    if forecasts.duplicated(
        subset=["product_id", "week_start"]
    ).any():
        raise ValueError("Duplicate product-week forecasts found.")

    if forecasts["forecast_units"].isna().any():
        raise ValueError("Missing forecast values found.")

    if not np.isfinite(forecasts["forecast_units"]).all():
        raise ValueError("Non-finite forecast values found.")

    if (forecasts["forecast_units"] < 0).any():
        raise ValueError("Negative forecast values found.")

    if forecasts.loc[
        ~forecasts["is_active"],
        "forecast_units"
    ].ne(0).any():
        raise ValueError(
            "Inactive products have non-zero forecasts."
        )

    forecasts = forecasts.sort_values(
        ["product_id", "week_start"]
    ).reset_index(drop=True)

    OUTPUT_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    forecasts.to_csv(
        OUTPUT_PATH,
        index=False
    )

    print("\nFINAL FORECAST VALIDATION")
    print("-" * 60)
    print(f"Total records: {len(forecasts)}")
    print(f"Products: {forecasts['product_id'].nunique()}")
    print(f"Forecast weeks: {forecasts['week_start'].nunique()}")
    print(
        f"Forecast period: "
        f"{forecasts['week_start'].min().date()} to "
        f"{forecasts['week_start'].max().date()}"
    )
    print(
        f"Minimum forecast: "
        f"{forecasts['forecast_units'].min():.2f}"
    )
    print(
        f"Maximum forecast: "
        f"{forecasts['forecast_units'].max():.2f}"
    )
    print(
        f"Total forecast units: "
        f"{forecasts['forecast_units'].sum():.2f}"
    )

    print(f"\nForecasts saved to: {OUTPUT_PATH}")

    return forecasts



def main():
    """Load the model, generate forecasts and save results."""

    print("Loading final forecasting model...")

    model, feature_columns = load_final_model()

    print("Loading forecasting data...")

    data = data_loader.load_forecasting_data()

    print("Preparing historical and future datasets...")

    historical, future = prepare_forecast_inputs(data)

    print("\nGenerating final demand forecasts...")

    forecasts = generate_final_forecasts(
        model=model,
        feature_columns=feature_columns,
        historical=historical,
        future=future,
        product_features=data["product_features"]
    )

    validate_and_save_forecasts(forecasts)

    print("\nFinal demand forecasting completed.")


if __name__ == "__main__":
    main()
