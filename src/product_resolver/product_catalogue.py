from sqlalchemy import text


PRODUCT_CATALOGUE_QUERY = """
    SELECT
        product_id,
        product_name
    FROM cleaned.products
    WHERE
        product_id IS NOT NULL
        AND product_name IS NOT NULL
    ORDER BY
        product_name,
        product_id;
"""


def fetch_product_catalogue(engine):
    """Fetch the authoritative product ID/name pairs from PostgreSQL."""
    if engine is None:
        raise ValueError("A valid SQLAlchemy engine is required.")

    with engine.connect() as connection:
        rows = connection.execute(
            text(PRODUCT_CATALOGUE_QUERY)
        ).mappings().all()

    catalogue = []
    seen_ids = set()

    for row in rows:
        product_id = str(row["product_id"]).strip()
        product_name = str(row["product_name"]).strip()

        if not product_id or not product_name:
            continue

        if product_id in seen_ids:
            raise ValueError(
                f"Duplicate product ID in catalogue: {product_id}"
            )

        seen_ids.add(product_id)
        catalogue.append({
            "product_id": product_id,
            "product_name": product_name,
        })

    if not catalogue:
        raise ValueError(
            "The product catalogue is empty. "
            "No valid product IDs and names were retrieved."
        )

    return catalogue
