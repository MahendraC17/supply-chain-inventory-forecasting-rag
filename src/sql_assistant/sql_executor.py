
from time import perf_counter

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError


STATEMENT_TIMEOUT_MS = 15000


def execution_error(message, execution_time_ms=None, sql=None, error_type=None):
    response = {
        "status": "error",
        "sql": sql,
        "columns": [],
        "rows": [],
        "row_count": 0,
        "execution_time_ms": execution_time_ms,
        "explanation": message
    }

    if error_type:
        response["error_type"] = error_type

    return response


def execute_sql(validation_result, engine):
    """Execute validated SQL against PostgreSQL."""

    start_time = perf_counter()

    if not isinstance(validation_result, dict) or validation_result.get("valid") is not True:
        return execution_error("SQL validation did not pass.")

    sql = validation_result.get("sql")

    if not sql:
        return execution_error("No validated SQL query was provided.")

    if engine is None:
        return execution_error("Database engine is not available.")

    try:
        with engine.connect() as connection:
            with connection.begin():

                connection.execute(text("SET TRANSACTION READ ONLY"))

                connection.execute(
                    text(f"SET LOCAL statement_timeout = '{STATEMENT_TIMEOUT_MS}ms'")
                )

                result = connection.execute(text(sql))

                columns = list(result.keys())
                rows = [
                    dict(row)
                    for row in result.mappings().all()
                ]

        execution_time_ms = round(
            (perf_counter() - start_time) * 1000, 2
        )

        return {
            "status": "success",
            "sql": sql,
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
            "execution_time_ms": execution_time_ms,
            "explanation": "SQL query executed successfully."
        }

    except SQLAlchemyError as e:
        execution_time_ms = round(
            (perf_counter() - start_time) * 1000, 2
        )

        return execution_error(
            message="Database query execution failed.",
            execution_time_ms=execution_time_ms,
            sql=sql,
            error_type=type(e).__name__
        )

    except Exception as e:
        execution_time_ms = round(
            (perf_counter() - start_time) * 1000, 2
        )

        return execution_error(
            message="An unexpected error occurred during SQL execution.",
            execution_time_ms=execution_time_ms,
            sql=sql,
            error_type=type(e).__name__
        )
