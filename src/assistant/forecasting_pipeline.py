
from decimal import Decimal
from datetime import date, datetime

from sqlalchemy import bindparam, text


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



def get_product_scope(engine, query):
    """Resolve product IDs from an explicit SKU or a mentioned category."""

    import re

    product_ids = sorted(set(re.findall(r"\bP\d+\b", query.upper())))
    if product_ids:
        return product_ids

    category_query = text("""
        SELECT DISTINCT category
        FROM cleaned.products
        WHERE category IS NOT NULL
    """)

    with engine.connect() as connection:
        categories = [row[0] for row in connection.execute(category_query).all()]

    query_lower = query.casefold()
    matched_categories = [
        category for category in categories
        if category and category.casefold() in query_lower
    ]

    if not matched_categories:
        return None

    product_query = text("""
        SELECT product_id
        FROM cleaned.products
        WHERE category IN :categories
        ORDER BY product_id
    """).bindparams(bindparam('categories', expanding=True))

    with engine.connect() as connection:
        rows = connection.execute(
            product_query,
            {"categories": matched_categories},
        ).all()

    return [row[0] for row in rows]


def get_forecast_data(engine, product_ids=None):
    """Retrieve the latest persisted forecast batch for the requested products."""

    product_filter = ""
    parameters = {}

    if product_ids is not None:
        product_filter = "AND f.product_id IN :product_ids"
        parameters["product_ids"] = product_ids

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
        {product_filter}
        ORDER BY f.week_start, f.product_id
    """.format(product_filter=product_filter))
    if product_ids is not None:
        query = query.bindparams(bindparam("product_ids", expanding=True))

    with engine.connect() as connection:
        rows = connection.execute(
            query,
            parameters,
        ).mappings().all()

    return serialize_rows(rows)


def get_latest_inventory(engine, product_ids=None):
    """Retrieve latest inventory records for the requested products."""

    product_filter = ""
    parameters = {}

    if product_ids is not None:
        product_filter = "AND i.product_id IN :product_ids"
        parameters["product_ids"] = product_ids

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
        {product_filter}
        ORDER BY i.product_id, i.warehouse_id
    """.format(product_filter=product_filter))
    if product_ids is not None:
        query = query.bindparams(bindparam("product_ids", expanding=True))

    with engine.connect() as connection:
        rows = connection.execute(
            query,
            parameters,
        ).mappings().all()

    return serialize_rows(rows)


def get_latest_recommendations(engine, product_ids=None):
    """Retrieve latest replenishment recommendations for requested products."""

    product_filter = ""
    parameters = {}

    if product_ids is not None:
        product_filter = "AND r.product_id IN :product_ids"
        parameters["product_ids"] = product_ids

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
        {product_filter}
        ORDER BY r.product_id, r.warehouse_id
    """.format(product_filter=product_filter))
    if product_ids is not None:
        query = query.bindparams(bindparam("product_ids", expanding=True))

    with engine.connect() as connection:
        rows = connection.execute(
            query,
            parameters,
        ).mappings().all()

    return serialize_rows(rows)


def query_requires_inventory(query):
    """Identify queries that need current stock or replenishment evidence."""

    inventory_terms = (
        "inventory", "stock", "stockout", "replenish", "reorder",
        "safety stock", "on-hand", "on hand", "available units",
    )
    query_lower = query.casefold()
    return any(term in query_lower for term in inventory_terms)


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
        product_ids = get_product_scope(engine, query)
        forecast_records = get_forecast_data(engine, product_ids)

        if query_requires_inventory(query):
            inventory_records = get_latest_inventory(engine, product_ids)
            recommendation_records = get_latest_recommendations(engine, product_ids)
        else:
            inventory_records = []
            recommendation_records = []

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
