
from src.sql_assistant.sql_generator import sql_generator
from src.sql_assistant.sql_validator import validate_sql
from src.sql_assistant.sql_executor import execute_sql
from src.sql_assistant.sql_response_formatter import format_sql_response


def pipeline_error(query, stage, message, **metadata):
    return {
        "status": "error",
        "query": query,
        "answer": message,
        "failed_stage": stage,
        **metadata
    }


def sql_pipeline(query, engine):
    """Run the complete SQL assistant pipeline."""

    # 1. Generate SQL
    generation_result = sql_generator(query)

    if generation_result["status"] != "success":
        return pipeline_error(
            query,
            "sql_generation",
            generation_result["explanation"],
            generation_result=generation_result
        )

    # 2. Validate SQL
    try:
        validation_result = validate_sql(generation_result["sql"])
    except Exception as e:
        return pipeline_error(
            query,
            "sql_validation",
            "SQL validation failed.",
            generation_result=generation_result,
            error_type=type(e).__name__
        )

    if not validation_result["valid"]:
        return pipeline_error(
            query,
            "sql_validation",
            validation_result["explanation"],
            generation_result=generation_result,
            validation_result=validation_result
        )

    # 3. Execute SQL
    execution_result = execute_sql(
        validation_result=validation_result,
        engine=engine
    )

    if execution_result["status"] != "success":
        return pipeline_error(
            query,
            "sql_execution",
            execution_result["explanation"],
            generation_result=generation_result,
            validation_result=validation_result,
            execution_result=execution_result
        )

    # 4. Format business response
    try:
        response = format_sql_response(
            query=query,
            generation_result=generation_result,
            execution_result=execution_result
        )
    except Exception as e:
        return pipeline_error(
            query,
            "response_formatting",
            "Failed to generate the business response.",
            generation_result=generation_result,
            validation_result=validation_result,
            execution_result=execution_result,
            error_type=type(e).__name__
        )

    response["pipeline"] = {
        "generation": "success",
        "validation": "success",
        "execution": "success",
        "response_formatting": (
            "success" if response["status"] == "success" else "failed"
        )
    }

    response["generation_result"] = generation_result
    response["validation_result"] = validation_result
    response["execution_result"] = execution_result

    return response
