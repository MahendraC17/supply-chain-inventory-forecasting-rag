
import sqlglot
from sqlglot import exp


ALLOWED_SCHEMA = "cleaned"

ALLOWED_OBJECTS = {
    "customers",
    "products",
    "vendors",
    "warehouses",
    "sales",
    "inventory",
    "forecast_output",
    "reorder_recommendation",
    "vw_weekly_sku_sales",
    "vw_forecasting_history",
    "vw_future_forecast_calendar",
    "vw_forecast_features"
}

BLOCKED_FUNCTIONS = {
    "PG_SLEEP",
    "PG_TERMINATE_BACKEND",
    "PG_CANCEL_BACKEND",
    "PG_READ_FILE",
    "PG_READ_BINARY_FILE",
    "PG_WRITE_FILE",
    "PG_LS_DIR",
    "PG_STAT_FILE",
    "SET_CONFIG",
    "CURRENT_SETTING",
    "DBLINK",
    "DBLINK_EXEC",
    "LO_IMPORT",
    "LO_EXPORT",
    "PG_ADVISORY_LOCK",
    "PG_TRY_ADVISORY_LOCK"
}

MAX_ROWS = 500


def validation_error(message):
    return {
        "valid": False,
        "sql": None,
        "explanation": message
    }


def validate_sql(sql):
    """Validate generated PostgreSQL SQL before execution."""

    if not isinstance(sql, str) or not sql.strip():
        return validation_error("SQL query cannot be empty.")

    try:
        statements = [
            statement
            for statement in sqlglot.parse(sql, read="postgres")
            if statement is not None
        ]
    except sqlglot.errors.ParseError:
        return validation_error("Invalid PostgreSQL syntax.")

    if len(statements) != 1:
        return validation_error("Only one SQL statement is permitted.")

    parsed_sql = statements[0]

    if not isinstance(parsed_sql, exp.Select):
        return validation_error("Only SELECT queries are permitted.")

    # Prevent data-modifying operations, including those inside CTEs.
    forbidden_types = (
        exp.Insert,
        exp.Update,
        exp.Delete,
        exp.Create,
        exp.Drop,
        exp.Alter,
        exp.Command,
        exp.Transaction,
        exp.Commit,
        exp.Rollback,
        exp.Grant,
        exp.Revoke
    )

    for node in parsed_sql.walk():
        if isinstance(node, forbidden_types):
            return validation_error("Forbidden SQL operation detected.")

        # Block potentially dangerous PostgreSQL functions.
        if isinstance(node, exp.Func):
            function_name = (
                node.name if isinstance(node, exp.Anonymous)
                else node.sql_name()
            ).upper()

            if function_name in BLOCKED_FUNCTIONS:
                return validation_error(
                    f"Blocked SQL function detected: {function_name}"
                )

    # Validate referenced tables and views.
    cte_names = {
        cte.alias_or_name.lower()
        for cte in parsed_sql.find_all(exp.CTE)
    }

    tables = parsed_sql.find_all(exp.Table)

    if not tables:
        return validation_error(
            "The query must reference an approved database table or view."
        )

    for table in tables:
        table_name = table.name.lower()
        schema_name = table.db.lower() if table.db else None

        if table.catalog:
            return validation_error(
                "Cross-database references are not permitted."
            )

        if table_name in cte_names:
            if schema_name:
                return validation_error(
                    "CTE references must not use a database schema."
                )
            continue

        if schema_name != ALLOWED_SCHEMA:
            return validation_error(
                f"Unauthorized schema reference: {schema_name or 'unspecified'}."
            )

        if table_name not in ALLOWED_OBJECTS:
            return validation_error(
                f"Unauthorized database object: {table_name}."
            )

    # Prevent SELECT INTO and row-locking queries.
    if parsed_sql.find(exp.Into):
        return validation_error("SELECT INTO is not permitted.")

    lock_type = getattr(exp, "Lock", None)

    if lock_type and parsed_sql.find(lock_type):
        return validation_error("Row-locking queries are not permitted.")

    # Enforce maximum result size.
    existing_limit = parsed_sql.args.get("limit")

    if existing_limit is None:
        parsed_sql.limit(MAX_ROWS, copy=False)
    else:
        limit_expression = existing_limit.expression

        if isinstance(limit_expression, exp.Literal) and limit_expression.is_number:
            try:
                if 0 <= int(limit_expression.this) <= MAX_ROWS:
                    pass
                else:
                    parsed_sql.set(
                        "limit",
                        exp.Limit(
                            expression=exp.Literal.number(MAX_ROWS)
                        )
                    )
            except (ValueError, TypeError):
                parsed_sql.set(
                    "limit",
                    exp.Limit(
                        expression=exp.Literal.number(MAX_ROWS)
                    )
                )
        else:
            parsed_sql.set(
                "limit",
                exp.Limit(
                    expression=exp.Literal.number(MAX_ROWS)
                )
            )

    validated_sql = parsed_sql.sql(dialect="postgres")

    return {
        "valid": True,
        "sql": validated_sql,
        "explanation": "SQL query passed validation."
    }
