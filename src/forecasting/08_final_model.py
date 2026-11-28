
"""
Training the final XGBoost demand forecasting model
using all eligible historical data through 28 December 2025.
"""

import importlib
import json
from pathlib import Path
import pandas as pd
data_loader = importlib.import_module("src.forecasting.02_data_loader")
feature_engineering = importlib.import_module("src.forecasting.03_feature_engineering")
model_training = importlib.import_module("src.forecasting.05_model_training")


# Configuration

TRAINING_CUTOFF = pd.Timestamp("2025-12-28")

OUTPUT_DIRECTORY = Path("models")

MODEL_FILENAME = "xgboost_final_model.json"
FEATURES_FILENAME = "xgboost_feature_columns.json"
METADATA_FILENAME = "xgboost_training_metadata.json"


def prepare_final_training_data(data):
    """Prepare historical features available at the final cutoff."""

    prepared = feature_engineering.prepare_historical_features(data)

    historical = prepared.copy()

    historical["week_start"] = pd.to_datetime(
        historical["week_start"]
    )

    # Retain observations available at the final training cutoff.
    historical = historical[
        historical["week_start"] <= TRAINING_CUTOFF
    ].copy()

    if historical.empty:
        raise ValueError("No historical training data available.")

    # Validate the training cutoff.
    if historical["week_start"].max() > TRAINING_CUTOFF:
        raise ValueError("Future observations detected in training data.")

    # Validate the training target.
    if historical["target_units"].isna().any():
        raise ValueError("Missing target values found in training data.")

    # Validate product-week uniqueness.
    if historical.duplicated(
        subset=["product_id", "week_start"]
    ).any():
        raise ValueError("Duplicate product-week records found.")

    return historical



def train_final_model(historical):
    """Train XGBoost using all eligible historical observations."""

    X_train, y_train, feature_columns = (
        model_training.create_training_matrix(historical)
    )

    if X_train.empty or y_train.empty:
        raise ValueError("Training matrix is empty.")

    model = model_training.create_model()

    model.fit(X_train, y_train)

    return model, feature_columns, X_train, y_train




def save_final_model(
    model,
    feature_columns,
    historical,
    X_train,
    y_train
):
    """Save the trained model, feature columns and metadata."""

    OUTPUT_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    model_path = OUTPUT_DIRECTORY / MODEL_FILENAME
    features_path = OUTPUT_DIRECTORY / FEATURES_FILENAME
    metadata_path = OUTPUT_DIRECTORY / METADATA_FILENAME

    # Save the XGBoost model.
    model.save_model(str(model_path))

    # Save the exact training feature-column order.
    with open(features_path, "w", encoding="utf-8") as file:
        json.dump(feature_columns, file, indent=4)

    # Record the model configuration.
    parameter_names = [
        "n_estimators",
        "learning_rate",
        "max_depth",
        "min_child_weight",
        "subsample",
        "colsample_bytree",
        "reg_lambda",
        "reg_alpha",
        "objective",
        "eval_metric",
        "tree_method",
        "random_state"
    ]

    model_parameters = model.get_params()

    selected_parameters = {
        name: model_parameters[name]
        for name in parameter_names
    }

    metadata = {
        "training_cutoff": TRAINING_CUTOFF.strftime("%Y-%m-%d"),
        "training_start": historical["week_start"].min().strftime("%Y-%m-%d"),
        "training_end": historical["week_start"].max().strftime("%Y-%m-%d"),
        "training_records": len(X_train),
        "product_count": int(historical["product_id"].nunique()),
        "feature_count": len(feature_columns),
        "target": "target_units",
        "model": "XGBoost",
        "model_parameters": selected_parameters
    }

    with open(metadata_path, "w", encoding="utf-8") as file:
        json.dump(metadata, file, indent=4)

    print("\nFinal model artifacts saved:")
    print(f"Model: {model_path}")
    print(f"Features: {features_path}")
    print(f"Metadata: {metadata_path}")


def main():
    """Load data, train and save the final forecasting model."""

    print("Loading forecasting data...")

    data = data_loader.load_forecasting_data()

    print("\nPreparing final training dataset...")

    historical = prepare_final_training_data(data)

    print(f"Training cutoff: {TRAINING_CUTOFF.date()}")
    print(f"Historical records: {len(historical)}")
    print(f"Products: {historical['product_id'].nunique()}")
    print(
        f"Historical date range: "
        f"{historical['week_start'].min().date()} to "
        f"{historical['week_start'].max().date()}"
    )

    print("\nTraining final XGBoost model...")

    model, feature_columns, X_train, y_train = train_final_model(
        historical
    )

    print("\nModel training completed.")

    print(f"Training records: {len(X_train)}")
    print(f"Features: {len(feature_columns)}")

    save_final_model(
        model=model,
        feature_columns=feature_columns,
        historical=historical,
        X_train=X_train,
        y_train=y_train
    )

    print("\nFinal model training pipeline completed.")


if __name__ == "__main__":
    main()
