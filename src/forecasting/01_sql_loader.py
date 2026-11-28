"""
Centralised SQL queries storage for the forecasting pipeline 
"""

# Historical weekly sales aggregated by SKU
WEEKLY_SALES_QUERY = """
SELECT *
FROM cleaned.vw_weekly_sku_sales;
"""

# Historical demand with product lifecycle information
FORECASTING_HISTORY_QUERY = """
SELECT *
FROM cleaned.vw_forecasting_history;
"""

# Historical forecasting features
FORECAST_FEATURES_QUERY = """
SELECT *
FROM cleaned.vw_forecast_features;
"""

# Future forecasting calendar, including product lifecycle
# and promotional information
FUTURE_FORECAST_CALENDAR_QUERY = """
SELECT *
FROM cleaned.vw_future_forecast_calendar;
"""

# Historical forecast origins for rolling-origin backtesting
BACKTEST_ORIGINS_QUERY = """
SELECT *
FROM cleaned.vw_backtest_origins;
"""


# Central registry of queries
FORECASTING_QUERIES = {
    "weekly_sales": WEEKLY_SALES_QUERY,
    "forecasting_history": FORECASTING_HISTORY_QUERY,
    "forecast_features": FORECAST_FEATURES_QUERY,
    "backtest_origins": BACKTEST_ORIGINS_QUERY,
    "future_forecast_calendar": FUTURE_FORECAST_CALENDAR_QUERY}


def get_query(query_name):
    """Return a SQL query using its registered name."""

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
