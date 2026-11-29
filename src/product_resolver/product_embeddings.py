
import hashlib
import json
from pathlib import Path

import numpy as np

from src.rag.embeddings import (
    embed_documents,
    embed_query
)


DEFAULT_CACHE_PATH = Path(
    "data/cache/product_embeddings.npz"
)


def calculate_catalogue_fingerprint(products):
    """
    Generate a fingerprint from product IDs and names.

    The fingerprint changes whenever a product is added,
    removed, renamed or assigned a different ID.
    """

    catalogue_data = [
        {
            "product_id": product["product_id"],
            "product_name": product["product_name"]
        }
        for product in products
    ]

    serialized = json.dumps(
        catalogue_data,
        sort_keys=True,
        ensure_ascii=False
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def validate_catalogue(products):
    """
    Validate the product records before embedding generation.
    """

    if not products:
        raise ValueError(
            "Cannot generate embeddings for an empty product catalogue."
        )

    required_fields = {
        "product_id",
        "product_name"
    }

    for product in products:
        if not required_fields.issubset(product):
            raise ValueError(
                "Each product must contain product_id and product_name."
            )

        if not product["product_id"] or not product["product_name"]:
            raise ValueError(
                "Product IDs and names cannot be empty."
            )


def generate_product_embeddings(products):
    """
    Generate normalized embeddings for product names.

    Returns:
        numpy.ndarray:
            Embedding matrix with one row per product.
    """

    validate_catalogue(products)

    product_names = [
        product["product_name"]
        for product in products
    ]

    embeddings = embed_documents(product_names)

    embeddings = np.asarray(
        embeddings,
        dtype=np.float32
    )

    if embeddings.ndim != 2:
        raise ValueError(
            "Product embeddings must be a two-dimensional matrix."
        )

    if embeddings.shape[0] != len(products):
        raise ValueError(
            "The number of embeddings does not match "
            "the number of products."
        )

    if not np.isfinite(embeddings).all():
        raise ValueError(
            "Product embeddings contain invalid numerical values."
        )

    return embeddings


def save_product_embeddings(
    products,
    embeddings,
    fingerprint,
    cache_path=DEFAULT_CACHE_PATH
):
    """
    Persist product IDs, names and embeddings together.

    Keeping IDs and names in the same cache preserves
    the correspondence between each embedding and product.
    """

    cache_path = Path(cache_path)
    cache_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    product_ids = np.asarray(
        [product["product_id"] for product in products],
        dtype=str
    )

    product_names = np.asarray(
        [product["product_name"] for product in products],
        dtype=str
    )

    temporary_path = cache_path.with_name(
        cache_path.name + ".tmp"
    )

    with temporary_path.open("wb") as file:
        np.savez_compressed(
            file,
            product_ids=product_ids,
            product_names=product_names,
            embeddings=embeddings,
            fingerprint=np.asarray(fingerprint)
        )

    temporary_path.replace(cache_path)


def load_cached_product_embeddings(
    fingerprint,
    cache_path=DEFAULT_CACHE_PATH
):
    """
    Load cached embeddings only when the catalogue fingerprint
    matches the current product catalogue.
    """

    cache_path = Path(cache_path)

    if not cache_path.exists():
        return None

    try:
        with np.load(
            cache_path,
            allow_pickle=False
        ) as cache:

            cached_fingerprint = str(
                cache["fingerprint"].item()
            )

            if cached_fingerprint != fingerprint:
                return None

            product_ids = cache["product_ids"].tolist()
            product_names = cache["product_names"].tolist()

            embeddings = np.asarray(
                cache["embeddings"],
                dtype=np.float32
            )

        if len(product_ids) != len(product_names):
            return None

        if embeddings.ndim != 2:
            return None

        if embeddings.shape[0] != len(product_ids):
            return None

        if not np.isfinite(embeddings).all():
            return None

        products = [
            {
                "product_id": product_id,
                "product_name": product_name
            }
            for product_id, product_name
            in zip(product_ids, product_names)
        ]

        return {
            "products": products,
            "embeddings": embeddings
        }

    except (
        OSError,
        KeyError,
        ValueError,
        EOFError
    ):
        return None


def load_or_create_product_embeddings(
    products,
    cache_path=DEFAULT_CACHE_PATH
):
    """
    Load cached embeddings or generate and save new embeddings.

    The cache is reused only when the current catalogue
    exactly matches the cached catalogue fingerprint.
    """

    validate_catalogue(products)

    fingerprint = calculate_catalogue_fingerprint(
        products
    )

    cached_data = load_cached_product_embeddings(
        fingerprint=fingerprint,
        cache_path=cache_path
    )

    if cached_data is not None:
        print(
            "Loaded product embeddings from cache:",
            len(cached_data["products"]),
            "products"
        )

        return cached_data

    print(
        "Product embedding cache is missing or outdated. "
        "Generating embeddings..."
    )

    embeddings = generate_product_embeddings(
        products
    )

    save_product_embeddings(
        products=products,
        embeddings=embeddings,
        fingerprint=fingerprint,
        cache_path=cache_path
    )

    print(
        "Generated and cached product embeddings:",
        len(products),
        "products"
    )

    return {
        "products": products,
        "embeddings": embeddings
    }


def embed_product_query(query):
    """
    Generate an embedding for a user-provided product phrase.

    Uses the query instruction configured in the existing
    NorthStar embedding module.
    """

    if not isinstance(query, str) or not query.strip():
        raise ValueError(
            "A non-empty product query is required."
        )

    return embed_query(query.strip())
