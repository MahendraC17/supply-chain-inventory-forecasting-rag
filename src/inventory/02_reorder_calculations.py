
"""
Calculate warehouse-level inventory reorder recommendations.
"""

import math
import pandas as pd
import importlib
data_loader = importlib.import_module("src.inventory.01_data_loader")


SNAPSHOT_DATE = pd.Timestamp("2025-12-28")

REVIEW_CYCLE_DAYS = 21

ABC_SERVICE_LEVELS = {
    "A": {"service_level": 0.97, "z_score": 1.88},
    "B": {"service_level": 0.95, "z_score": 1.65},
    "C": {"service_level": 0.90, "z_score": 1.28}
}

LEAD_TIME_SAFETY_MULTIPLIER = 1.20

LONG_LEAD_TIME_VENDORS = ["V03", "V06"]


def calculate_abc_classification(weekly_sales):
    """
    Classify products using trailing 12-month delivered revenue.

    A = first 80% cumulative revenue
    B = next 15%
    C = remaining 5%
    """

    start_date = SNAPSHOT_DATE - pd.Timedelta(days=364)

    sales = weekly_sales.copy()

    sales["week_start"] = pd.to_datetime(sales["week_start"])

    sales = sales[
        (sales["week_start"] >= start_date)
        & (sales["week_start"] <= SNAPSHOT_DATE)
    ]

    revenue = (
        sales.groupby("product_id")["net_revenue"]
        .sum()
        .reset_index()
    )

    revenue = revenue.sort_values(
        "net_revenue",
        ascending=False
    ).reset_index(drop=True)

    total_revenue = revenue["net_revenue"].sum()

    if total_revenue <= 0:
        raise ValueError("Trailing 12-month revenue is not positive.")

    revenue["cumulative_share_before"] = (
        revenue["net_revenue"].cumsum() - revenue["net_revenue"]
    ) / total_revenue

    revenue["abc_class"] = "C"

    revenue.loc[
        revenue["cumulative_share_before"] < 0.80,
        "abc_class"
    ] = "A"

    revenue.loc[
        (revenue["cumulative_share_before"] >= 0.80)
        & (revenue["cumulative_share_before"] < 0.95),
        "abc_class"
    ] = "B"

    return revenue[["product_id", "abc_class"]]


def calculate_warehouse_allocation(warehouse_allocation):
    """
    Calculate each warehouse's share of a product's historical demand.
    """

    allocation = warehouse_allocation.copy()

    allocation["total_product_units"] = (
        allocation.groupby("product_id")["shipped_units"]
        .transform("sum")
    )

    allocation["allocation_share"] = (
        allocation["shipped_units"]
        / allocation["total_product_units"]
    )

    if allocation["allocation_share"].isna().any():
        raise ValueError("Invalid warehouse allocation shares found.")

    allocation_check = (
        allocation.groupby("product_id")["allocation_share"]
        .sum()
    )

    if not (allocation_check.sub(1).abs() < 0.000001).all():
        raise ValueError("Warehouse allocations do not sum to 100%.")

    return allocation[
        ["product_id", "warehouse_id", "allocation_share"]
    ]


def calculate_demand_error_std(backtesting_errors):
    """
    Calculate SKU-level forecast error standard deviation.

    When a SKU-week has predictions from multiple overlapping folds,
    retain the prediction from the latest fold.
    """

    errors = backtesting_errors.copy()

    errors["forecast_week"] = pd.to_datetime(
        errors["forecast_week"]
    )

    errors = errors.sort_values(
        ["product_id", "forecast_week", "fold_id"]
    )

    errors = errors.drop_duplicates(
        subset=["product_id", "forecast_week"],
        keep="last"
    )

    error_std = (
        errors.groupby("product_id")["xgboost_forecast_error"]
        .std()
        .reset_index(name="weekly_error_std")
    )

    return error_std


def calculate_category_error_fallback(error_std, products):
    """
    Use category median forecast-error variability for products
    without sufficient backtesting history.
    """

    error_data = error_std.merge(
        products[["product_id", "category"]],
        on="product_id",
        how="left"
    )

    category_std = (
        error_data.groupby("category")["weekly_error_std"]
        .median()
        .to_dict()
    )

    overall_std = error_data["weekly_error_std"].median()

    return category_std, overall_std



def calculate_recent_warehouse_demand(weekly_sales, allocation):
    """
    Estimate warehouse demand using the latest four historical weeks.
    """

    sales = weekly_sales.copy()

    sales["week_start"] = pd.to_datetime(sales["week_start"])

    latest_week = sales["week_start"].max()

    recent_sales = sales[
        sales["week_start"] >= latest_week - pd.Timedelta(days=21)
    ]

    recent_demand = (
        recent_sales.groupby("product_id")["shipped_units"]
        .sum()
        .reset_index(name="recent_28_day_units")
    )

    recent_demand = recent_demand.merge(
        allocation,
        on="product_id",
        how="inner"
    )

    recent_demand["warehouse_28_day_units"] = (
        recent_demand["recent_28_day_units"]
        * recent_demand["allocation_share"]
    )

    recent_demand["average_daily_demand"] = (
        recent_demand["warehouse_28_day_units"] / 28
    )

    return recent_demand[
        [
            "product_id",
            "warehouse_id",
            "average_daily_demand"
        ]
    ]


def prepare_recommendation_inputs(data):
    """
    Merge forecasts, inventory, product, vendor and warehouse data.
    """

    forecasts = data["forecasts"].copy()
    inventory = data["inventory"].copy()
    products = data["products"].copy()
    vendors = data["vendors"].copy()
    warehouses = data["warehouses"].copy()

    forecasts["week_start"] = pd.to_datetime(
        forecasts["week_start"]
    )

    inventory["snapshot_date"] = pd.to_datetime(
        inventory["snapshot_date"]
    )

    allocation = calculate_warehouse_allocation(
        data["warehouse_allocation"]
    )

    forecasts = forecasts.merge(
        allocation,
        on="product_id",
        how="inner"
    )

    forecasts["warehouse_forecast_units"] = (
        forecasts["forecast_units"]
        * forecasts["allocation_share"]
    )

    warehouse_forecasts = (
        forecasts.groupby(
            ["product_id", "warehouse_id"]
        )["warehouse_forecast_units"]
        .sum()
        .reset_index()
    )

    warehouse_forecasts["average_daily_forecast"] = (
        warehouse_forecasts["warehouse_forecast_units"] / 56
    )

    warehouse_forecasts["review_cycle_demand"] = (
        warehouse_forecasts["average_daily_forecast"]
        * REVIEW_CYCLE_DAYS
    )

    inputs = inventory.merge(
        warehouse_forecasts,
        on=["product_id", "warehouse_id"],
        how="left"
    )

    inputs = inputs.merge(
        products,
        on="product_id",
        how="left"
    )

    inputs = inputs.merge(
        vendors,
        on="vendor_id",
        how="left"
    )

    inputs = inputs.merge(
        warehouses,
        on="warehouse_id",
        how="left"
    )

    recent_demand = calculate_recent_warehouse_demand(
        data["weekly_sales"],
        allocation
    )

    inputs = inputs.merge(
        recent_demand,
        on=["product_id", "warehouse_id"],
        how="left"
    )

    abc = calculate_abc_classification(
        data["weekly_sales"]
    )

    inputs = inputs.merge(
        abc,
        on="product_id",
        how="left"
    )

    error_std = calculate_demand_error_std(
        data["backtesting_errors"]
    )

    inputs = inputs.merge(
        error_std,
        on="product_id",
        how="left"
    )

    category_std, overall_std = calculate_category_error_fallback(
        error_std,
        products
    )

    inputs["weekly_error_std"] = inputs.apply(
        lambda row: (
            row["weekly_error_std"]
            if pd.notna(row["weekly_error_std"])
            else category_std.get(row["category"], overall_std)
        ),
        axis=1
    )

    inputs = inputs.merge(
        allocation,
        on=["product_id", "warehouse_id"],
        how="left"
    )

    inputs["warehouse_error_std"] = (
        inputs["weekly_error_std"]
        * inputs["allocation_share"]
    )

    return inputs


def calculate_reorder_levels(inputs):
    """
    Calculate safety stock, reorder point and order-up-to level.
    """

    recommendations = inputs.copy()

    recommendations["lead_time_days"] = (
        recommendations["avg_actual_lead_time_2025"]
        .where(
            recommendations["avg_actual_lead_time_2025"].notna(),
            recommendations["contracted_lead_time_days"]
        )
    )

    recommendations["abc_class"] = (
        recommendations["abc_class"].fillna("C")
    )

    recommendations["z_score"] = recommendations[
        "abc_class"
    ].map(
        lambda value: ABC_SERVICE_LEVELS[value]["z_score"]
    )

    recommendations["lead_time_weeks"] = (
        recommendations["lead_time_days"] / 7
    )

    recommendations["safety_stock"] = (
        recommendations["z_score"]
        * recommendations["warehouse_error_std"]
        * recommendations["lead_time_weeks"].apply(math.sqrt)
    )

    recommendations.loc[
        recommendations["vendor_id"].isin(
            LONG_LEAD_TIME_VENDORS
        ),
        "safety_stock"
    ] *= LEAD_TIME_SAFETY_MULTIPLIER

    recommendations["reorder_point"] = (
        recommendations["average_daily_forecast"]
        * recommendations["lead_time_days"]
        + recommendations["safety_stock"]
    )

    recommendations["order_up_to_level"] = (
        recommendations["reorder_point"]
        + recommendations["review_cycle_demand"]
    )

    recommendations["safety_stock"] = (
        recommendations["safety_stock"].apply(math.ceil)
    )

    recommendations["reorder_point"] = (
        recommendations["reorder_point"].apply(math.ceil)
    )

    recommendations["order_up_to_level"] = (
        recommendations["order_up_to_level"].apply(math.ceil)
    )

    recommendations["inventory_position"] = (
        recommendations["on_hand_units"]
        + recommendations["on_order_units"]
    )

    recommendations["recommended_order_qty"] = (
        recommendations["order_up_to_level"]
        - recommendations["inventory_position"]
    ).clip(lower=0).apply(math.ceil)

    return recommendations


def apply_inventory_policies(recommendations):
    """
    Apply lifecycle, overstock, warehouse-capacity and stock rules.
    """

    recommendations = recommendations.copy()

    recommendations["warehouse_utilisation"] = (
        recommendations.groupby("warehouse_id")["on_hand_units"]
        .transform("sum")
        / recommendations["capacity_units"]
    )

    recommendations["days_of_inventory"] = (
        recommendations["on_hand_units"]
        / recommendations["average_daily_demand"].replace(0, pd.NA)
    )

    recommendations["reason_code"] = "no_action"

    recommendations["recommended_order_qty"] = (
        recommendations["recommended_order_qty"].fillna(0)
    )

    # Discontinued products must not be replenished.
    discontinued = (
        recommendations["discontinue_date"].notna()
        & (
            pd.to_datetime(recommendations["discontinue_date"])
            <= SNAPSHOT_DATE
        )
    )

    recommendations.loc[
        discontinued,
        "recommended_order_qty"
    ] = 0

    recommendations.loc[
        discontinued,
        "reason_code"
    ] = "discontinued_no_replenishment"

    # Warehouse utilisation above 90% holds non-promotional replenishment.
    capacity_hold = (
        (recommendations["warehouse_utilisation"] > 0.90)
        & ~discontinued
    )

    recommendations.loc[
        capacity_hold,
        "recommended_order_qty"
    ] = 0

    recommendations.loc[
        capacity_hold,
        "reason_code"
    ] = "capacity_hold"

    # Overstock above 120 days requires clearance review.
    clearance_review = (
        (recommendations["days_of_inventory"] > 120)
        & ~discontinued
        & ~capacity_hold
    )

    recommendations.loc[
        clearance_review,
        "recommended_order_qty"
    ] = 0

    recommendations.loc[
        clearance_review,
        "reason_code"
    ] = "overstock_hold"

    # Overstock above 90 days is held.
    overstock = (
        (recommendations["days_of_inventory"] > 90)
        & (recommendations["days_of_inventory"] <= 120)
        & ~discontinued
        & ~capacity_hold
    )

    recommendations.loc[
        overstock,
        "recommended_order_qty"
    ] = 0

    recommendations.loc[
        overstock,
        "reason_code"
    ] = "overstock_hold"

    # Critical inventory below seven days.
    critical = (
        (recommendations["days_of_inventory"] < 7)
        & (recommendations["recommended_order_qty"] > 0)
        & ~discontinued
        & ~capacity_hold
        & ~clearance_review
        & ~overstock
    )

    recommendations.loc[
        critical,
        "reason_code"
    ] = "critical_stock"

    # Remaining positive recommendations.
    replenish = (
        (recommendations["recommended_order_qty"] > 0)
        & (recommendations["reason_code"] == "no_action")
    )

    recommendations.loc[
        replenish,
        "reason_code"
    ] = "replenish"

    return recommendations



def generate_recommendations(data):
    """
    Generate, validate and prepare warehouse-level recommendations.
    """

    inputs = prepare_recommendation_inputs(data)

    recommendations = calculate_reorder_levels(inputs)

    recommendations = apply_inventory_policies(recommendations)

    recommendations["snapshot_date"] = SNAPSHOT_DATE

    # Validate before removing intermediate calculation columns.
    validate_recommendations(recommendations, inputs)

    recommendations = recommendations.rename(
        columns={"on_order_units": "incoming_stock"}
    )

    output_columns = [
        "product_id",
        "warehouse_id",
        "snapshot_date",
        "safety_stock",
        "reorder_point",
        "order_up_to_level",
        "on_hand_units",
        "incoming_stock",
        "recommended_order_qty",
        "reason_code"
    ]

    recommendations = recommendations[output_columns].copy()

    recommendations = recommendations.sort_values(
        ["product_id", "warehouse_id"]
    ).reset_index(drop=True)

    return recommendations



def validate_recommendations(recommendations, inputs):
    """
    Validate reorder calculations and inventory policy conditions.
    """

    print("\n" + "=" * 55)
    print("REORDER RECOMMENDATION VALIDATION")
    print("=" * 55)

    # 1. ABC classification
    abc_counts = inputs[
        ["product_id", "abc_class"]
    ].drop_duplicates()["abc_class"].value_counts()

    print("\n1. ABC Classification")
    print(abc_counts.sort_index())

    expected_abc = {"A": 25, "B": 8, "C": 6}

    actual_abc = abc_counts.to_dict()

    print("Expected:", expected_abc)
    print("Actual:", actual_abc)
    print("PASS" if actual_abc == expected_abc else "CHECK")

    # 2. Warehouse allocation
    allocation_check = (
        inputs.groupby("product_id")["allocation_share"]
        .first()
    )

    allocation_sums = (
        inputs[["product_id", "warehouse_id", "allocation_share"]]
        .drop_duplicates()
        .groupby("product_id")["allocation_share"]
        .sum()
    )

    invalid_allocations = (
        (allocation_sums - 1).abs() > 0.000001
    ).sum()

    print("\n2. Warehouse Allocation")
    print("Products:", len(allocation_sums))
    print("Invalid allocation totals:", invalid_allocations)
    print(
        "PASS"
        if invalid_allocations == 0
        else "FAIL"
    )

    # 3. Calculation validity
    numeric_columns = [
        "safety_stock",
        "reorder_point",
        "order_up_to_level",
        "recommended_order_qty"
    ]

    missing_values = recommendations[numeric_columns].isna().sum().sum()

    negative_values = (
        recommendations[numeric_columns] < 0
    ).sum().sum()

    print("\n3. Calculation Validity")
    print("Missing values:", missing_values)
    print("Negative values:", negative_values)

    print(
        "PASS"
        if missing_values == 0 and negative_values == 0
        else "FAIL"
    )

    
    # 4. Warehouse capacity
    capacity_warehouses = (
        recommendations.groupby("warehouse_id")[
            "warehouse_utilisation"
        ].first()
    )

    over_capacity = capacity_warehouses[
        capacity_warehouses > 0.90
    ]

    capacity_holds = recommendations[
        recommendations["reason_code"] == "capacity_hold"
    ]

    print("\n4. Warehouse Capacity")
    print("Warehouse utilisation:")
    print((capacity_warehouses * 100).round(2).astype(str) + "%")

    print("\nWarehouses above 90% utilisation:")
    print(over_capacity)

    print("\nCapacity-held recommendations:", len(capacity_holds))

    invalid_capacity_holds = capacity_holds[
        ~capacity_holds["warehouse_id"].isin(
            over_capacity.index
        )
    ]

    print("Invalid capacity holds:", len(invalid_capacity_holds))

    print(
        "PASS"
        if len(invalid_capacity_holds) == 0
        else "FAIL"
    )


    # 5. Discontinued products
    discontinued_products = inputs[
        inputs["discontinue_date"].notna()
        & (
            pd.to_datetime(inputs["discontinue_date"])
            <= SNAPSHOT_DATE
        )
    ][["product_id", "warehouse_id"]]

    discontinued_check = recommendations.merge(
        discontinued_products.assign(discontinued=True),
        on=["product_id", "warehouse_id"],
        how="left"
    )

    invalid_discontinued = discontinued_check[
        (discontinued_check["discontinued"] == True)
        & (discontinued_check["recommended_order_qty"] != 0)
    ]

    print("\n5. Discontinued Products")
    print("Discontinued combinations:", len(discontinued_products))
    print("Invalid replenishment recommendations:", len(invalid_discontinued))

    print(
        "PASS"
        if len(invalid_discontinued) == 0
        else "FAIL"
    )

    # 6. Order quantity reconciliation
    expected_order_qty = (
        recommendations["order_up_to_level"]
        - recommendations["on_hand_units"]
        - recommendations["on_order_units"]
    ).clip(lower=0)

    # Policy restrictions may reduce the calculated quantity to zero.
    unrestricted_qty = expected_order_qty.sum()

    actual_qty = recommendations[
        "recommended_order_qty"
    ].sum()

    print("\n6. Order Quantity")
    print("Unrestricted order quantity:", unrestricted_qty)
    print("Final recommended order quantity:", actual_qty)
    print("Difference due to policy restrictions:", unrestricted_qty - actual_qty)

    print("\n" + "=" * 55)
    print("VALIDATION COMPLETED")
    print("=" * 55)



def main():

    data = data_loader.prepare_inventory_data()

    recommendations = generate_recommendations(data)

    print("\nReorder Recommendation Summary")
    print(f"Total recommendations: {len(recommendations)}")

    print("\nReason code distribution:")
    print(recommendations["reason_code"].value_counts())

    print(
        "\nTotal recommended order quantity:",
        recommendations["recommended_order_qty"].sum()
    )


if __name__ == "__main__":
    main()


if __name__ == "__main__":
    main()
