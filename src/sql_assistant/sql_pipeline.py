from src.sql_assistant.sql_generator import sql_generator
from src.sql_assistant.sql_validator import validate_sql
from src.sql_assistant.sql_executor import execute_sql
from src.sql_assistant.sql_response_formatter import format_sql_response

from src.product_resolver.product_catalogue import fetch_product_catalogue
from src.product_resolver.product_resolver import resolve_product


def pipeline_error(query, stage, message, **metadata):
    return {
        "status": "error",
        "query": query,
        "answer": message,
        "failed_stage": stage,
        **metadata,
    }


def sql_pipeline(query, engine):
    """Run product-name matching, SQL generation, validation and execution."""
    if not isinstance(query, str) or not query.strip():
        return pipeline_error(
            query=query,
            stage="input_validation",
            message="Please provide a valid business question.",
        )

    if engine is None:
        return pipeline_error(
            query=query,
            stage="input_validation",
            message="Database engine is not available.",
        )

    query = query.strip()

    # 1. Load the small authoritative product catalogue and match names.
    # A missing product mention is normal and must not block general SQL.
    try:
        products = fetch_product_catalogue(engine)
        product_resolution = resolve_product(query, products)
    except Exception as exc:
        return pipeline_error(
            query=query,
            stage="product_resolution",
            message="Unable to read or match the product catalogue.",
            error_type=type(exc).__name__,
            error=str(exc),
        )

    if product_resolution["status"] == "ambiguous":
        candidate_lines = [
            f"- {item['product_name']} ({item['product_id']})"
            for item in product_resolution.get("candidates", [])
        ]
        return {
            "status": "ambiguous",
            "query": query,
            "answer": (
                "The product name matches more than one catalogue item. "
                "Please specify the model:\n\n"
                + "\n".join(candidate_lines)
            ),
            "failed_stage": "product_resolution",
            "product_resolution": product_resolution,
            "sources": ["cleaned.products"],
        }

    resolved_products = (
        product_resolution["matched_products"]
        if product_resolution["status"] == "resolved"
        else []
    )

    # 2. Generate SQL. No product match means the original query is
    # passed through unchanged; category/general questions are not blocked.
    try:
        generation_result = sql_generator(
            query=query,
            resolved_products=resolved_products,
        )

        if generation_result["status"] != "success":
            return pipeline_error(
                query=query,
                stage="sql_generation",
                message=generation_result["explanation"],
                product_resolution=product_resolution,
                generation_result=generation_result,
            )
    except Exception as exc:
        return pipeline_error(
            query=query,
            stage="sql_generation",
            message="SQL generation failed.",
            product_resolution=product_resolution,
            error_type=type(exc).__name__,
            error=str(exc),
        )

    # 3. Validate generated SQL.
    try:
        validation_result = validate_sql(generation_result["sql"])

        if not validation_result["valid"]:
            return pipeline_error(
                query=query,
                stage="sql_validation",
                message=validation_result["explanation"],
                product_resolution=product_resolution,
                generation_result=generation_result,
                validation_result=validation_result,
            )
    except Exception as exc:
        return pipeline_error(
            query=query,
            stage="sql_validation",
            message="SQL validation failed.",
            product_resolution=product_resolution,
            generation_result=generation_result,
            error_type=type(exc).__name__,
            error=str(exc),
        )

    # 4. Execute validated SQL.
    try:
        execution_result = execute_sql(
            validation_result=validation_result,
            engine=engine,
        )

        if execution_result["status"] != "success":
            return pipeline_error(
                query=query,
                stage="sql_execution",
                message=execution_result["explanation"],
                product_resolution=product_resolution,
                generation_result=generation_result,
                validation_result=validation_result,
                execution_result=execution_result,
            )
    except Exception as exc:
        return pipeline_error(
            query=query,
            stage="sql_execution",
            message="SQL execution failed.",
            product_resolution=product_resolution,
            generation_result=generation_result,
            validation_result=validation_result,
            error_type=type(exc).__name__,
            error=str(exc),
        )

    # 5. Format the business response.
    try:
        response = format_sql_response(
            query=query,
            generation_result=generation_result,
            execution_result=execution_result,
        )
    except Exception as exc:
        return pipeline_error(
            query=query,
            stage="response_formatting",
            message="Failed to generate the business response.",
            product_resolution=product_resolution,
            generation_result=generation_result,
            validation_result=validation_result,
            execution_result=execution_result,
            error_type=type(exc).__name__,
            error=str(exc),
        )

    response["pipeline"] = {
        "product_resolution": product_resolution["status"],
        "generation": "success",
        "validation": "success",
        "execution": "success",
        "response_formatting": (
            "success" if response.get("status") == "success" else "failed"
        ),
    }
    response["product_resolution"] = product_resolution
    response["generation_result"] = generation_result
    response["validation_result"] = validation_result
    response["execution_result"] = execution_result

    return response
