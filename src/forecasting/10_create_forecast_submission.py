
"""
Create the required forecast submission file
and persist forecasts into PostgreSQL.
"""

import numpy as np
import pandas as pd
from pathlib import Path
from sqlalchemy import text
from src.db.database import create_database_engine


PROJECT_ROOT = Path(__file__).resolve().parents[2]
INPUT_FILE = (PROJECT_ROOT / "data" / "processed" / "final_forecasts.csv")
OUTPUT_FILE = PROJECT_ROOT / "forecast_submission.csv"

EXPECTED_WEEKS = [
    "2025-12-29",
    "2026-01-05",
    "2026-01-12",
    "2026-01-19",
    "2026-01-26",
    "2026-02-02",
    "2026-02-09",
    "2026-02-16"]


def create_submission():

    forecasts = pd.read_csv(INPUT_FILE)

    required_columns = [
        "product_id",
        "week_start",
        "forecast_units"
    ]

    missing_columns = [
        column for column in required_columns
        if column not in forecasts.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    submission = forecasts[required_columns].copy()

    submission["product_id"] = (
        submission["product_id"].astype(str)
    )

    submission["week_start"] = pd.to_datetime(
        submission["week_start"]
    ).dt.strftime("%Y-%m-%d")

    submission["forecast_units"] = pd.to_numeric(
        submission["forecast_units"],
        errors="raise"
    )

    # Validate record count and coverage

    if len(submission) != 320:
        raise ValueError(
            "Expected exactly 320 forecast records."
        )

    if submission["product_id"].nunique() != 40:
        raise ValueError(
            "Expected exactly 40 products."
        )

    if submission["week_start"].nunique() != 8:
        raise ValueError(
            "Expected exactly 8 forecast weeks."
        )

    if sorted(submission["week_start"].unique()) != EXPECTED_WEEKS:
        raise ValueError(
            "Forecast weeks do not match the required period."
        )

    if submission.duplicated(
        subset=["product_id", "week_start"]
    ).any():
        raise ValueError(
            "Duplicate product-week records found."
        )

    if submission.isnull().any().any():
        raise ValueError(
            "Missing values found in submission."
        )

    if not np.isfinite(
        submission["forecast_units"]
    ).all():
        raise ValueError(
            "Non-finite forecast values found."
        )

    if (submission["forecast_units"] < 0).any():
        raise ValueError(
            "Negative forecast values found."
        )

    submission = submission.sort_values(
        ["product_id", "week_start"]
    ).reset_index(drop=True)

    # Save CSV submission

    submission.to_csv(
        OUTPUT_FILE,
        index=False,
        float_format="%.6f"
    )

    print("FORECAST SUBMISSION VALIDATED")
    print("--------------------------------")
    print(f"Records: {len(submission)}")
    print(f"Products: {submission['product_id'].nunique()}")
    print(f"Weeks: {submission['week_start'].nunique()}")
    print(
        f"Total forecast units: "
        f"{submission['forecast_units'].sum():.2f}"
    )
    print(f"Output: {OUTPUT_FILE}")

    return submission


def save_forecasts_to_database(submission):

    engine = create_database_engine()

    records = []

    for row in submission.itertuples(index=False):

        records.append({
            "product_id": row.product_id,
            "week_start": pd.to_datetime(
                row.week_start
            ).date(),
            "forecast_units": round(
                float(row.forecast_units), 6
            )
        })

    insert_query = text("""
        INSERT INTO cleaned.forecast_output (
            product_id,
            week_start,
            forecast_units
        )
        VALUES (
            :product_id,
            :week_start,
            :forecast_units
        )
        ON CONFLICT (product_id, week_start)
        DO UPDATE SET
            forecast_units = EXCLUDED.forecast_units,
            generated_at = CURRENT_TIMESTAMP;
    """)

    with engine.begin() as connection:

        connection.execute(
            insert_query,
            records
        )

    print("\nFORECASTS SAVED TO DATABASE")
    print("--------------------------------")
    print(f"Records submitted: {len(records)}")


def validate_database_reconciliation(submission):

    engine = create_database_engine()

    query = text("""
        SELECT
            product_id,
            week_start,
            forecast_units
        FROM cleaned.forecast_output
        ORDER BY product_id, week_start;
    """)

    with engine.connect() as connection:

        database_forecasts = pd.read_sql(
            query,
            connection
        )

    database_forecasts["week_start"] = pd.to_datetime(
        database_forecasts["week_start"]
    ).dt.strftime("%Y-%m-%d")

    if len(database_forecasts) != 320:
        raise ValueError(
            "Database does not contain exactly 320 records."
        )

    comparison = submission.merge(
        database_forecasts,
        on=["product_id", "week_start"],
        how="outer",
        suffixes=("_csv", "_db"),
        indicator=True
    )

    if (comparison["_merge"] != "both").any():
        raise ValueError(
            "CSV and database product-week records do not match."
        )

    if not np.allclose(
        comparison["forecast_units_csv"],
        comparison["forecast_units_db"],
        atol=0.000001
    ):
        raise ValueError(
            "CSV and database forecast values do not match."
        )

    print("\nDATABASE RECONCILIATION PASSED")
    print("--------------------------------")
    print(f"CSV records: {len(submission)}")
    print(f"Database records: {len(database_forecasts)}")
    print("Product-week records: MATCH")
    print("Forecast values: MATCH")


def main():

    submission = create_submission()

    save_forecasts_to_database(submission)

    validate_database_reconciliation(submission)


if __name__ == "__main__":
    main()
