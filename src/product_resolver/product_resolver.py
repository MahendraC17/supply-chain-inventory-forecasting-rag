import re


TOKEN_PATTERN = re.compile(r"[a-z0-9]+")

# These terms describe the question, not the product being requested.
QUERY_STOPWORDS = {
    "a", "an", "the", "for", "of", "in", "on", "at", "to", "from",
    "with", "and", "or", "by", "over", "during", "between", "across",
    "show", "find", "get", "give", "tell", "what", "which", "how",
    "much", "many", "compare", "comparison", "analyse", "analyze",
    "check", "list", "identify", "explain", "sales", "sale", "revenue",
    "profit", "inventory", "stock", "stockout", "stockouts", "forecast",
    "forecasting", "demand", "replenishment", "reorder", "orders",
    "units", "quantity", "quantities", "sold", "selling", "purchase",
    "purchased", "generated", "performance", "trend", "trends",
    "last", "past", "previous", "current", "month", "months", "week",
    "weeks", "year", "years", "quarter", "quarters", "day", "days",
    "during", "since", "latest", "total", "average", "by", "per",
    "category", "categories", "product", "products",
}


def _tokens(value):
    return TOKEN_PATTERN.findall(str(value).lower())


def _normalise(value):
    return " ".join(_tokens(value))


def _query_product_tokens(query):
    return {
        token
        for token in _tokens(query)
        if token not in QUERY_STOPWORDS
    }


def _result(status, match_type=None, matched_products=None, candidates=None):
    return {
        "status": status,
        "match_type": match_type,
        "matched_products": matched_products or [],
        "candidates": candidates or [],
    }


def resolve_product(query, products):
    """
    Resolve a product only from catalogue names or exact catalogue IDs.

    Matching is deliberately deterministic:
    - Exact product ID.
    - Exact product name.
    - At least two meaningful name tokens shared with the query.
    - If multiple products tie for the strongest match, return ambiguous.

    No embeddings, LLM calls, phrase extraction, or semantic ranking are used.
    """
    if not isinstance(query, str) or not query.strip():
        raise ValueError("A non-empty query is required.")

    if not isinstance(products, list) or not products:
        raise ValueError("A non-empty product catalogue is required.")

    query_text = query.strip()
    query_upper = query_text.upper()

    # 1. Exact product ID match.
    id_matches = [
        product for product in products
        if re.search(
            r"(?<![A-Z0-9])"
            + re.escape(str(product["product_id"]).upper())
            + r"(?![A-Z0-9])",
            query_upper,
        )
    ]

    if id_matches:
        return _result(
            status="resolved",
            match_type="exact_product_id",
            matched_products=id_matches,
        )

    # 2. Exact product-name match, ignoring punctuation/case.
    normalised_query = _normalise(query_text)
    exact_matches = []

    for product in products:
        normalised_name = _normalise(product["product_name"])
        if normalised_name and re.search(
            r"(?<![a-z0-9])"
            + re.escape(normalised_name)
            + r"(?![a-z0-9])",
            normalised_query,
        ):
            exact_matches.append(product)

    if exact_matches:
        return _result(
            status="resolved",
            match_type="exact_product_name",
            matched_products=exact_matches,
        )

    # 3. Simple token overlap for shortened names, e.g. "RO purifier".
    query_tokens = _query_product_tokens(query_text)

    # A single generic token is not enough to identify an SKU.
    if len(query_tokens) < 2:
        return _result(status="no_product_mention")

    candidates = []

    for product in products:
        name_tokens = set(_tokens(product["product_name"]))
        overlap = query_tokens.intersection(name_tokens)

        if len(overlap) >= 2:
            candidates.append({
                "product_id": product["product_id"],
                "product_name": product["product_name"],
                "matched_terms": sorted(overlap),
                "match_score": len(overlap),
            })

    if not candidates:
        return _result(status="no_product_mention")

    candidates.sort(
        key=lambda item: (
            -item["match_score"],
            item["product_name"].lower(),
            item["product_id"],
        )
    )

    highest_score = candidates[0]["match_score"]
    best_candidates = [
        item for item in candidates
        if item["match_score"] == highest_score
    ]

    if len(best_candidates) > 1:
        return _result(
            status="ambiguous",
            match_type="name_token_overlap",
            candidates=best_candidates,
        )

    matched = best_candidates[0]
    product = next(
        item for item in products
        if item["product_id"] == matched["product_id"]
    )

    return _result(
        status="resolved",
        match_type="name_token_overlap",
        matched_products=[{
            **product,
            "matched_terms": matched["matched_terms"],
        }],
        candidates=candidates,
    )
