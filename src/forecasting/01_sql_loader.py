"""
SQL retrieves data and audit information
"""

# Historical demand
WEEKLY_SALES_QUERY = """SELECT * FROM cleaned.vw_weekly_sku_sales;"""

FORECASTING_HISTORY_QUERY = """SELECT * FROM cleaned.vw_forecasting_history;"""

FORECAST_FEATURES_QUERY = """SELECT * FROM cleaned.vw_forecast_features;"""

# Future forecasting info
FUTURE_FORECAST_CALENDAR_QUERY = """SELECT * FROM cleaned.vw_future_forecast_calendar;"""

# Product clumns
PRODUCT_FEATURES_QUERY = """SELECT product_id, category, brand, vendor_id, unit_cost_inr, mrp_inr, weight_kg FROM cleaned.products;"""

# Backtesting configs
BACKTEST_ORIGINS_QUERY = """SELECT * FROM cleaned.vw_backtest_origins;"""

# Central registry
FORECASTING_QUERIES = {
    "weekly_sales": WEEKLY_SALES_QUERY,
    "forecasting_history": FORECASTING_HISTORY_QUERY,
    "forecast_features": FORECAST_FEATURES_QUERY,
    "future_forecast_calendar": FUTURE_FORECAST_CALENDAR_QUERY,
    "product_features": PRODUCT_FEATURES_QUERY,
    "backtest_origins": BACKTEST_ORIGINS_QUERY}


# Query retrieval
def get_query(query_name):
    """Return a registered SQL query by its name."""

    if query_name not in FORECASTING_QUERIES:
        raise ValueError(f"Unknown forecasting query: {query_name}")

    return FORECASTING_QUERIES[query_name]


def main():
    """Display the available forecasting queries."""

    print("Available forecasting queries:")

    for query_name in FORECASTING_QUERIES:
        print(f"- {query_name}")


if __name__ == "__main__":
    main()
