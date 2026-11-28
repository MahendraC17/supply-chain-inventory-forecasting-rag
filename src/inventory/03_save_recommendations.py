
"""
Generate and save inventory reorder recommendations to PostgreSQL.
"""

import importlib
import math
import pandas as pd

from sqlalchemy import text
from src.db.database import create_database_engine


SNAPSHOT_DATE = "2025-12-28"

REQUIRED_COLUMNS = [
    "product_id",
    "warehouse_id",
    "snapshot_date",
    "safety_stock",
    "reorder_point",
    "order_up_to_level",
    "on_hand_units",
    "incoming_stock",
    "recommended_order_qty",
    "reason_code"
]


def load_recommendations():
    """
    Load inventory data and generate reorder recommendations.
    """

    data_loader = importlib.import_module(
        "src.inventory.01_data_loader"
    )

    calculations = importlib.import_module(
        "src.inventory.02_reorder_calculations"
    )

    data = data_loader.prepare_inventory_data()

    recommendations = calculations.generate_recommendations(data)

    return recommendations, data


def validate_recommendations(recommendations, inventory):
    """
    Validate recommendation structure and inventory combinations.
    """

    print("\nValidating recommendations...")

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in recommendations.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    if recommendations.empty:
        raise ValueError("No recommendations generated.")

    if recommendations[REQUIRED_COLUMNS].isna().any().any():
        raise ValueError("Recommendations contain missing values.")

    if recommendations.duplicated(
        subset=["product_id", "warehouse_id", "snapshot_date"]
    ).any():
        raise ValueError("Duplicate recommendation keys found.")

    numeric_columns = [
        "safety_stock",
        "reorder_point",
        "order_up_to_level",
        "on_hand_units",
        "incoming_stock",
        "recommended_order_qty"
    ]

    if (recommendations[numeric_columns] < 0).any().any():
        raise ValueError("Negative values found in recommendations.")

    if not (
        pd.to_datetime(recommendations["snapshot_date"])
        == pd.Timestamp(SNAPSHOT_DATE)
    ).all():
        raise ValueError("Unexpected snapshot date.")

    # Verify recommendation combinations against the inventory snapshot.
    expected_keys = set(
        zip(
            inventory["product_id"],
            inventory["warehouse_id"]
        )
    )

    actual_keys = set(
        zip(
            recommendations["product_id"],
            recommendations["warehouse_id"]
        )
    )

    if expected_keys != actual_keys:
        missing = expected_keys - actual_keys
        unexpected = actual_keys - expected_keys

        raise ValueError(
            f"Inventory combination mismatch. "
            f"Missing: {len(missing)}, "
            f"Unexpected: {len(unexpected)}"
        )

    print("Validation passed.")
    print(f"Recommendation records: {len(recommendations)}")
    print(f"Inventory combinations: {len(expected_keys)}")


def save_recommendations(recommendations):
    """
    Insert or update recommendations in PostgreSQL.
    """

    query = text("""
        INSERT INTO cleaned.reorder_recommendation (
            product_id,
            warehouse_id,
            snapshot_date,
            safety_stock,
            reorder_point,
            order_up_to_level,
            current_stock,
            incoming_stock,
            recommended_order_qty,
            reason_code
        )
        VALUES (
            :product_id,
            :warehouse_id,
            :snapshot_date,
            :safety_stock,
            :reorder_point,
            :order_up_to_level,
            :current_stock,
            :incoming_stock,
            :recommended_order_qty,
            :reason_code
        )
        ON CONFLICT (
            product_id,
            warehouse_id,
            snapshot_date
        )
        DO UPDATE SET
            safety_stock = EXCLUDED.safety_stock,
            reorder_point = EXCLUDED.reorder_point,
            order_up_to_level = EXCLUDED.order_up_to_level,
            current_stock = EXCLUDED.current_stock,
            incoming_stock = EXCLUDED.incoming_stock,
            recommended_order_qty = EXCLUDED.recommended_order_qty,
            reason_code = EXCLUDED.reason_code,
            created_at = CURRENT_TIMESTAMP;
    """)

    records = []

    for _, row in recommendations.iterrows():

        records.append({
            "product_id": row["product_id"],
            "warehouse_id": row["warehouse_id"],
            "snapshot_date": pd.Timestamp(row["snapshot_date"]).date(),
            "safety_stock": int(row["safety_stock"]),
            "reorder_point": int(row["reorder_point"]),
            "order_up_to_level": int(row["order_up_to_level"]),
            "current_stock": int(row["on_hand_units"]),
            "incoming_stock": int(row["incoming_stock"]),
            "recommended_order_qty": int(row["recommended_order_qty"]),
            "reason_code": row["reason_code"]
        })

    engine = create_database_engine()

    try:
        with engine.begin() as connection:
            connection.execute(query, records)

        print(
            f"Saved {len(records)} recommendations "
            f"to cleaned.reorder_recommendation."
        )

    finally:
        engine.dispose()


def verify_saved_recommendations(recommendations):
    """
    Read saved recommendations and reconcile them with generated data.
    """

    query = text("""
        SELECT
            product_id,
            warehouse_id,
            snapshot_date,
            safety_stock,
            reorder_point,
            order_up_to_level,
            current_stock,
            incoming_stock,
            recommended_order_qty,
            reason_code
        FROM cleaned.reorder_recommendation
        WHERE snapshot_date = :snapshot_date;
    """)

    engine = create_database_engine()

    try:
        with engine.connect() as connection:

            saved = pd.read_sql_query(
                query,
                connection,
                params={"snapshot_date": SNAPSHOT_DATE}
            )

    finally:
        engine.dispose()

    generated = recommendations.copy()

    generated["snapshot_date"] = pd.to_datetime(
        generated["snapshot_date"]
    )

    saved["snapshot_date"] = pd.to_datetime(
        saved["snapshot_date"]
    )

    keys = [
        "product_id",
        "warehouse_id",
        "snapshot_date"
    ]

    numeric_columns = [
        "safety_stock",
        "reorder_point",
        "order_up_to_level",
        "on_hand_units",
        "incoming_stock",
        "recommended_order_qty"
    ]

    saved = saved.rename(
        columns={"current_stock": "on_hand_units"}
    )

    comparison = generated.merge(
        saved,
        on=keys,
        how="outer",
        suffixes=("_generated", "_saved"),
        indicator=True
    )

    missing_records = (
        comparison["_merge"] != "both"
    ).sum()

    mismatches = 0

    for column in numeric_columns:

        generated_values = comparison[
            f"{column}_generated"
        ]

        saved_values = comparison[
            f"{column}_saved"
        ]

        mismatch = (
            (generated_values - saved_values).abs() > 0.000001
        )

        mismatches += mismatch.sum()

    reason_mismatches = (
        comparison["reason_code_generated"]
        != comparison["reason_code_saved"]
    ).sum()

    print("\nDatabase Reconciliation")
    print("-" * 45)
    print(f"Generated records: {len(generated)}")
    print(f"Saved records: {len(saved)}")
    print(f"Missing or unexpected records: {missing_records}")
    print(f"Numeric mismatches: {mismatches}")
    print(f"Reason code mismatches: {reason_mismatches}")

    if (
        missing_records == 0
        and mismatches == 0
        and reason_mismatches == 0
    ):
        print("\nPASS: Database reconciliation successful.")
    else:
        raise ValueError(
            "Database reconciliation failed. "
            "Check the mismatches before proceeding."
        )


def main():

    print("=" * 55)
    print("INVENTORY REORDER RECOMMENDATION PIPELINE")
    print("=" * 55)

    recommendations, data = load_recommendations()

    validate_recommendations(
        recommendations,
        data["inventory"]
    )

    save_recommendations(recommendations)

    verify_saved_recommendations(recommendations)

    print("\nInventory recommendation pipeline completed.")


if __name__ == "__main__":
    main()
