
"""
Traindata-prep-model-v0.1 XGBoost models using rolling historical cutoffs
and generate recursive eight-week demand forecasts
"""

import importlib
import numpy as np
import pandas as pd
from xgboost import XGBRegressor
data_loader = importlib.import_module("src.forecasting.02_data_loader")

feature_engineering = importlib.import_module("src.forecasting.03_feature_engineering")

FORECAST_HORIZON = 8

MODEL_FEATURES = [
    # Demand history
    "lag_1",
    "lag_4",
    "lag_52",

    # Demand averages
    "rolling_avg_2",
    "rolling_avg_4",
    "rolling_avg_6",
    "rolling_avg_8",
    "rolling_avg_13",

    # Demand momentum
    "demand_change_4w",
    "demand_growth_4w",
    "demand_change_8w",
    "demand_growth_8w",

    # Demand volatility
    "demand_volatility_4w",
    "demand_volatility_8w",

    # Stockout exposure
    "stockout_rate_4w",
    "stockout_rate_8w",
    "stockout_rate_13w",
    "stockout_weeks_8w",

    # Calendar
    "month",
    "week_of_year",
    "month_sin",
    "month_cos",
    "week_sin",
    "week_cos",

    # Product lifecycle
    "active_days_in_week",
    "product_age_weeks",
    "partial_lifecycle_week",

    # Product attributes
    "unit_cost_inr",
    "mrp_inr",
    "weight_kg"
]


CATEGORICAL_FEATURES = [
    "category",
    "brand",
    "vendor_id"
]


# Model configuration

def create_model():
    """Create the XGBoost regressor."""

    model_parameters = {
        "n_estimators": 300,
        "learning_rate": 0.05,
        "max_depth": 4,
        "min_child_weight": 3,
        "subsample": 0.8,
        "colsample_bytree": 0.8,
        "reg_lambda": 1,
        "reg_alpha": 0,
        "objective": "reg:squarederror",
        "eval_metric": "rmse",
        "tree_method": "hist",
        "random_state": 42,
        "n_jobs": -1
    }

    return XGBRegressor(**model_parameters)


# Training matrix

def create_training_matrix(historical):
    """Create numerical training features and target."""

    training = historical.copy()

    training["product_id"] = training["product_id"].astype(str)

    features = training[MODEL_FEATURES].copy()

    # Encode product identifiers
    product_id_features = pd.get_dummies(
        training["product_id"],
        prefix="product",
        dtype=int
    )

    # Encode categorical product attributes
    categorical_features = pd.get_dummies(
        training[CATEGORICAL_FEATURES].fillna("Unknown").astype(str),
        columns=CATEGORICAL_FEATURES,
        prefix=CATEGORICAL_FEATURES,
        dtype=int
    )

    features = pd.concat(
        [
            features,
            product_id_features,
            categorical_features
        ],
        axis=1
    )

    features = features.replace(
        [np.inf, -np.inf],
        np.nan
    )

    target = pd.to_numeric(
        training["target_units"],
        errors="coerce"
    )

    valid_rows = target.notna()

    return (
        features.loc[valid_rows],
        target.loc[valid_rows],
        list(features.columns)
    )


# Recursive demand feature generation

def create_future_feature_row(
    product_id,
    forecast_week,
    promo_days,
    demand_history,
    stockout_history,
    launch_date,
    active_days_in_week,
    product_attributes
):
    """Create future features using historical values and predictions."""

    forecast_week = pd.Timestamp(forecast_week)

    # Sort previously observed and predicted demand
    previous_demand = sorted(
        [
            (date, value)
            for date, value in demand_history.items()
            if date < forecast_week
        ],
        key=lambda item: item[0]
    )

    demand_values = [
        value for _, value in previous_demand
    ]

    # Lag features use exact calendar offsets
    lag_1 = demand_history.get(
        forecast_week - pd.Timedelta(days=7),
        np.nan
    )

    lag_4 = demand_history.get(
        forecast_week - pd.Timedelta(days=28),
        np.nan
    )

    lag_52 = demand_history.get(
        forecast_week - pd.Timedelta(days=364),
        np.nan
    )

    # Rolling demand averages
    def rolling_mean(values, window):
        if len(values) < window:
            return np.nan

        return float(np.mean(values[-window:]))

    rolling_avg_2 = rolling_mean(demand_values, 2)
    rolling_avg_4 = rolling_mean(demand_values, 4)
    rolling_avg_6 = rolling_mean(demand_values, 6)
    rolling_avg_8 = rolling_mean(demand_values, 8)
    rolling_avg_13 = rolling_mean(demand_values, 13)

    # Demand momentum
    previous_avg_4 = (
        rolling_mean(demand_values[:-4], 4)
        if len(demand_values) >= 8
        else np.nan
    )

    previous_avg_8 = (
        rolling_mean(demand_values[:-8], 8)
        if len(demand_values) >= 16
        else np.nan
    )

    demand_change_4w = (
        rolling_avg_4 - previous_avg_4
        if pd.notna(rolling_avg_4) and pd.notna(previous_avg_4)
        else np.nan
    )

    demand_growth_4w = (
        demand_change_4w / previous_avg_4
        if pd.notna(demand_change_4w) and previous_avg_4 != 0
        else np.nan
    )

    demand_change_8w = (
        rolling_avg_8 - previous_avg_8
        if pd.notna(rolling_avg_8) and pd.notna(previous_avg_8)
        else np.nan
    )

    demand_growth_8w = (
        demand_change_8w / previous_avg_8
        if pd.notna(demand_change_8w) and previous_avg_8 != 0
        else np.nan
    )

    # Demand volatility
    def rolling_std(values, window):
        if len(values) < window:
            return np.nan

        return float(np.std(values[-window:], ddof=1))

    demand_volatility_4w = rolling_std(demand_values, 4)
    demand_volatility_8w = rolling_std(demand_values, 8)

    # Historical stockout exposure
    previous_stockouts = sorted(
        [
            (date, values)
            for date, values in stockout_history.items()
            if date < forecast_week
        ],
        key=lambda item: item[0]
    )

    stockout_days = [
        values["stockout_days"]
        for _, values in previous_stockouts
    ]

    stockout_flags = [
        values["stockout_flag"]
        for _, values in previous_stockouts
    ]

    def stockout_rate(window):
        if len(stockout_days) < window:
            return np.nan

        return float(
            sum(stockout_days[-window:]) / (window * 7)
        )

    stockout_rate_4w = stockout_rate(4)
    stockout_rate_8w = stockout_rate(8)
    stockout_rate_13w = stockout_rate(13)

    stockout_weeks_8w = (
        float(sum(stockout_flags[-8:]))
        if len(stockout_flags) >= 8
        else np.nan
    )

    # Calendar features
    month = forecast_week.month
    week_of_year = int(forecast_week.isocalendar().week)

    month_sin = np.sin(2 * np.pi * month / 12)
    month_cos = np.cos(2 * np.pi * month / 12)

    week_sin = np.sin(2 * np.pi * week_of_year / 52)
    week_cos = np.cos(2 * np.pi * week_of_year / 52)

    # Product age
    if pd.notna(launch_date):

        product_age_weeks = max(
            0,
            (forecast_week - pd.Timestamp(launch_date)).days // 7
        )

    else:
        product_age_weeks = np.nan

    promo_days = int(promo_days or 0)

    return {
        "product_id": product_id,

        # Demand history
        "lag_1": lag_1,
        "lag_4": lag_4,
        "lag_52": lag_52,

        # Demand averages
        "rolling_avg_2": rolling_avg_2,
        "rolling_avg_4": rolling_avg_4,
        "rolling_avg_6": rolling_avg_6,
        "rolling_avg_8": rolling_avg_8,
        "rolling_avg_13": rolling_avg_13,

        # Demand momentum
        "demand_change_4w": demand_change_4w,
        "demand_growth_4w": demand_growth_4w,
        "demand_change_8w": demand_change_8w,
        "demand_growth_8w": demand_growth_8w,

        # Demand volatility
        "demand_volatility_4w": demand_volatility_4w,
        "demand_volatility_8w": demand_volatility_8w,

        # Stockout exposure
        "stockout_rate_4w": stockout_rate_4w,
        "stockout_rate_8w": stockout_rate_8w,
        "stockout_rate_13w": stockout_rate_13w,
        "stockout_weeks_8w": stockout_weeks_8w,

        # Calendar
        "month": month,
        "week_of_year": week_of_year,
        "month_sin": month_sin,
        "month_cos": month_cos,
        "week_sin": week_sin,
        "week_cos": week_cos,

        # Promotion
        "promo_days": promo_days,
        "is_promotion_week": int(promo_days > 0),
        "promo_intensity": promo_days / 7,

        # Lifecycle
        "active_days_in_week": active_days_in_week,
        "product_age_weeks": product_age_weeks,
        "partial_lifecycle_week": int(
            0 < active_days_in_week < 7
        ),

        # Product attributes
        **product_attributes
    }


# Lifecycle information

def calculate_active_days(
    forecast_week,
    launch_date,
    discontinue_date
):
    """Calculate active product days within a forecast week."""

    week_start = pd.Timestamp(forecast_week)
    week_end = week_start + pd.Timedelta(days=6)

    active_start = week_start

    if pd.notna(launch_date):
        active_start = max(
            active_start,
            pd.Timestamp(launch_date)
        )

    active_end = week_end

    if pd.notna(discontinue_date):
        active_end = min(
            active_end,
            pd.Timestamp(discontinue_date)
        )

    if active_start > active_end:
        return 0

    return (active_end - active_start).days + 1


# Train and forecast one backtesting fold

def forecast_one_fold(
    historical,
    origin,
    all_products,
    product_features,
):
    """Train one model and generate recursive eight-week forecasts."""

    training_cutoff = pd.Timestamp(origin["training_cutoff"])
    fold_id = origin["fold_id"]

    # Historical data available at the training cutoff
    training = historical[
        historical["week_start"] <= training_cutoff
    ].copy()

    if training.empty:
        raise ValueError(
            f"No training data available for fold {fold_id}"
        )

    X_train, y_train, feature_columns = create_training_matrix(
        training
    )

    model = create_model()
    model.fit(X_train, y_train)

    # Demand and stockout history available at the cutoff
    demand_history = {}
    stockout_history = {}

    for product_id, group in training.groupby("product_id"):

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

    # Product lifecycle information
    lifecycle = (
        historical.groupby("product_id")
        .agg(
            launch_date=("launch_date", "min"),
            discontinue_date=("discontinue_date", "max")
        )
        .to_dict("index")
    )

    # Product attributes
    product_lookup = (
        product_features.set_index("product_id")[
            CATEGORICAL_FEATURES + [
                "unit_cost_inr",
                "mrp_inr",
                "weight_kg"
            ]
        ]
        .to_dict("index")
    )

    forecast_weeks = pd.date_range(
        start=training_cutoff + pd.Timedelta(days=7),
        periods=FORECAST_HORIZON,
        freq="W-MON"
    )

    forecasts = []

    for product_id in all_products:

        product_history = demand_history.get(product_id, {})
        product_stockouts = stockout_history.get(product_id, {})

        product_info = lifecycle.get(product_id, {})

        launch_date = product_info.get("launch_date")
        discontinue_date = product_info.get("discontinue_date")

        # Do not use lifecycle information that was not yet known
        # at the historical training cutoff.
        if pd.notna(launch_date) and pd.Timestamp(launch_date) > training_cutoff:
            launch_date = pd.NaT

        if pd.notna(discontinue_date) and pd.Timestamp(discontinue_date) > training_cutoff:
            discontinue_date = pd.NaT

        # Products without historical demand remain unforecasted
        # in historical backtesting.
        if not product_history:

            for forecast_week in forecast_weeks:

                forecasts.append({
                    "fold_id": fold_id,
                    "training_cutoff": training_cutoff,
                    "product_id": product_id,
                    "forecast_week": forecast_week,
                    "horizon": (
                        (forecast_week - forecast_weeks[0]).days // 7 + 1
                    ),
                    "xgboost_forecast": np.nan
                })

            continue

        already_discontinued = (
            pd.notna(discontinue_date)
            and pd.Timestamp(discontinue_date) <= training_cutoff
        )

        for horizon, forecast_week in enumerate(
            forecast_weeks,
            start=1
        ):

            if already_discontinued:

                prediction = 0.0

            else:

                # Historical planned promotion schedules are not
                # available for these backtesting periods.
                # Do not use realised future promotion activity.
                promo_days = 0

                active_days = calculate_active_days(
                    forecast_week=forecast_week,
                    launch_date=launch_date,
                    discontinue_date=discontinue_date
                )

                if active_days == 0:
                    prediction = 0.0

                else:

                    future_features = create_future_feature_row(
                        product_id=product_id,
                        forecast_week=forecast_week,
                        promo_days=promo_days,
                        demand_history=product_history,
                        stockout_history=product_stockouts,
                        launch_date=launch_date,
                        active_days_in_week=active_days,
                        product_attributes=product_lookup.get(
                            product_id,
                            {}
                        )
                    )

                    future_df = pd.DataFrame([future_features])

                    # Encode product identifier
                    product_dummies = pd.get_dummies(
                        future_df["product_id"],
                        prefix="product",
                        dtype=int
                    )

                    # Encode categorical attributes
                    categorical_dummies = pd.get_dummies(
                        future_df[CATEGORICAL_FEATURES].fillna(
                            "Unknown"
                        ).astype(str),
                        columns=CATEGORICAL_FEATURES,
                        prefix=CATEGORICAL_FEATURES,
                        dtype=int
                    )

                    future_df = pd.concat(
                        [
                            future_df.drop(
                                columns=["product_id"] + CATEGORICAL_FEATURES
                            ),
                            product_dummies,
                            categorical_dummies
                        ],
                        axis=1
                    )

                    # Match the training feature structure
                    future_df = future_df.reindex(
                        columns=feature_columns,
                        fill_value=0
                    )

                    future_df = future_df.replace(
                        [np.inf, -np.inf],
                        np.nan
                    )

                    prediction = float(
                        model.predict(future_df)[0]
                    )

                    prediction = max(0, prediction)

                    # Update demand history with the prediction.
                    # This supports recursive forecasting.
                    product_history[forecast_week] = prediction

            forecasts.append({
                "fold_id": fold_id,
                "training_cutoff": training_cutoff,
                "product_id": product_id,
                "forecast_week": forecast_week,
                "horizon": horizon,
                "xgboost_forecast": prediction
            })

    return pd.DataFrame(forecasts)


# Generate forecasts across all backtesting folds
def generate_xgboost_forecasts(data):
    """Generate XGBoost forecasts for all backtesting origins."""

    prepared = feature_engineering.prepare_forecasting_datasets(data)

    historical = prepared["historical_features"].copy()

    historical["week_start"] = pd.to_datetime(
        historical["week_start"]
    )

    all_products = sorted(
        data["product_features"]["product_id"].unique()
    )

    all_forecasts = []

    origins = prepared["backtest_origins"].sort_values(
        "training_cutoff"
    )

    for _, origin in origins.iterrows():

        print(
            f"\nTraining fold {origin['fold_id']} "
            f"with cutoff {origin['training_cutoff']}"
        )

        fold_forecasts = forecast_one_fold(
            historical=historical,
            origin=origin,
            all_products=all_products,
            product_features=data["product_features"]
        )

        all_forecasts.append(fold_forecasts)

    return pd.concat(
        all_forecasts,
        ignore_index=True
    )


def main():
    """Load data, train XGBoost models and generate forecasts."""

    data = data_loader.load_forecasting_data()

    forecasts = generate_xgboost_forecasts(data)

    print("\nXGBoost forecasting completed.")
    print(f"Total records: {len(forecasts)}")
    print(f"Backtesting folds: {forecasts['fold_id'].nunique()}")
    print(f"Products: {forecasts['product_id'].nunique()}")
    print(f"Forecast weeks: {forecasts['horizon'].nunique()}")
    print(
        f"Generated predictions: "
        f"{forecasts['xgboost_forecast'].notna().sum()}"
    )


if __name__ == "__main__":
    main()
