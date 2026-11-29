
from decimal import Decimal
from datetime import date, datetime

from sqlalchemy import text


def serialize_value(value):
    """Convert database values into JSON-compatible Python values."""

    if isinstance(value, Decimal):
        return str(value)

    if isinstance(value, (date, datetime)):
        return value.isoformat()

    return value


def serialize_rows(rows):
    """Convert database result rows into serializable dictionaries."""

    return [
        {
            key: serialize_value(value)
            for key, value in row.items()
        }
        for row in rows
    ]


def get_forecast_data(engine):
    """Retrieve the latest eight weeks of persisted demand forecasts."""

    query = text("""
        WITH latest_batch AS (
            SELECT MAX(generated_at) AS generated_at
            FROM cleaned.forecast_output
        ),
        forecast_weeks AS (
            SELECT DISTINCT f.week_start
            FROM cleaned.forecast_output AS f
            JOIN latest_batch AS lb
                ON f.generated_at = lb.generated_at
            WHERE f.week_start >= CURRENT_DATE
            ORDER BY f.week_start
            LIMIT 8
        )
        SELECT
            f.product_id,
            p.product_name,
            p.category,
            p.brand,
            f.week_start,
            f.forecast_units,
            f.generated_at
        FROM cleaned.forecast_output AS f
        JOIN cleaned.products AS p
            ON f.product_id = p.product_id
        JOIN latest_batch AS lb
            ON f.generated_at = lb.generated_at
        WHERE f.week_start IN (
            SELECT week_start
            FROM forecast_weeks
        )
        ORDER BY f.week_start, f.product_id
    """)

    with engine.connect() as connection:
        rows = connection.execute(query).mappings().all()

    return serialize_rows(rows)


def get_latest_inventory(engine):
    """Retrieve inventory records from the latest available snapshot."""

    query = text("""
        SELECT
            i.snapshot_date,
            i.product_id,
            p.product_name,
            p.category,
            i.warehouse_id,
            w.warehouse_name,
            w.city,
            i.on_hand_units,
            i.on_order_units,
            i.reorder_point,
            i.safety_stock,
            i.stockout_days
        FROM cleaned.inventory AS i
        JOIN cleaned.products AS p
            ON i.product_id = p.product_id
        JOIN cleaned.warehouses AS w
            ON i.warehouse_id = w.warehouse_id
        WHERE i.snapshot_date = (
            SELECT MAX(snapshot_date)
            FROM cleaned.inventory
        )
        ORDER BY i.product_id, i.warehouse_id
    """)

    with engine.connect() as connection:
        rows = connection.execute(query).mappings().all()

    return serialize_rows(rows)


def get_latest_recommendations(engine):
    """Retrieve replenishment recommendations from the latest snapshot."""

    query = text("""
        SELECT
            r.snapshot_date,
            r.product_id,
            p.product_name,
            p.category,
            r.warehouse_id,
            w.warehouse_name,
            w.city,
            r.safety_stock,
            r.reorder_point,
            r.order_up_to_level,
            r.current_stock,
            r.incoming_stock,
            r.recommended_order_qty,
            r.reason_code,
            r.created_at
        FROM cleaned.reorder_recommendation AS r
        JOIN cleaned.products AS p
            ON r.product_id = p.product_id
        JOIN cleaned.warehouses AS w
            ON r.warehouse_id = w.warehouse_id
        WHERE r.snapshot_date = (
            SELECT MAX(snapshot_date)
            FROM cleaned.reorder_recommendation
        )
        ORDER BY r.product_id, r.warehouse_id
    """)

    with engine.connect() as connection:
        rows = connection.execute(query).mappings().all()

    return serialize_rows(rows)


def forecasting_pipeline(query, engine):
    """
    Retrieve forecast, inventory and replenishment data for the assistant.

    The pipeline retrieves existing database outputs. It does not
    train forecasting models or perform additional risk calculations.
    """

    if not isinstance(query, str) or not query.strip():
        return {
            "status": "error",
            "reason": "The query is empty or invalid.",
            "data": None,
            "sources": [],
        }

    if engine is None:
        return {
            "status": "error",
            "reason": "A valid database engine is required.",
            "data": None,
            "sources": [],
        }

    try:
        forecast_records = get_forecast_data(engine)
        inventory_records = get_latest_inventory(engine)
        recommendation_records = get_latest_recommendations(engine)

        if not forecast_records:
            return {
                "status": "empty",
                "reason": "No persisted forecast records were found.",
                "data": {
                    "forecast": [],
                    "inventory": inventory_records,
                    "replenishment": recommendation_records,
                },
                "sources": [
                    "cleaned.forecast_output",
                    "cleaned.inventory",
                    "cleaned.reorder_recommendation",
                    "cleaned.products",
                    "cleaned.warehouses",
                ],
            }

        return {
            "status": "success",
            "query": query,
            "data": {
                "forecast": forecast_records,
                "inventory": inventory_records,
                "replenishment": recommendation_records,
            },
            "row_counts": {
                "forecast": len(forecast_records),
                "inventory": len(inventory_records),
                "replenishment": len(recommendation_records),
            },
            "sources": [
                "cleaned.forecast_output",
                "cleaned.inventory",
                "cleaned.reorder_recommendation",
                "cleaned.products",
                "cleaned.warehouses",
            ],
        }

    except Exception as exc:
        return {
            "status": "error",
            "reason": str(exc),
            "data": None,
            "sources": [],
        }
