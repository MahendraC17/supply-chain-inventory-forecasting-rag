
"""
NorthStar categorical data dictionary.

Defines:
1. Canonical categorical values stored in the database.
2. Alternative user-facing labels mapped to canonical values.
3. Cross-column category alignment.

Canonical values must be used when generating SQL.
"""

CATEGORICAL_DEFINITIONS = {

    "customers": {
        "is_active": {
            "description": "Indicates whether a customer account is active.",
            "values": {
                "Y": "Active customer",
                "N": "Inactive customer"
            }
        },
        "region": {
            "description": "Geographical region associated with the customer.",
            "values": {
                "East": "East region",
                "National": "National-level classification",
                "North": "North region",
                "South": "South region",
                "West": "West region"
            }
        },
        "segment": {
            "description": "Customer business segment.",
            "values": {
                "Distributor": "Distributor",
                "E-commerce Marketplace": "E-commerce marketplace",
                "Modern Trade": "Modern trade",
                "Regional Retailer": "Regional retailer"
            }
        }
    },

    "products": {
        "category": {
            "description": "Product category. Canonical values are lowercase.",
            "values": {
                "cooling": "Cooling products",
                "heating": "Heating products",
                "home_care": "Home care products",
                "kitchen": "Kitchen products",
                "personal_care": "Personal care products",
                "water": "Water products"
            }
        },
        "brand": {
            "description": "Product brand.",
            "values": {
                "AeroBreeze": "AeroBreeze",
                "AquaPure": "AquaPure",
                "ChefMate": "ChefMate",
                "HomeSpark": "HomeSpark",
                "StyleEdge": "StyleEdge",
                "ThermoCozy": "ThermoCozy"
            }
        },
        "lifecycle_status": {
            "description": "Current product lifecycle classification.",
            "values": {
                "Active": "Active product",
                "Discontinued": "Discontinued product",
                "New": "New product"
            }
        },
        "return_class": {
            "description": "Product classification used for return handling.",
            "values": {
                "Bulky": "Bulky product",
                "Hygiene-sensitive": "Hygiene-sensitive product",
                "Standard": "Standard product"
            }
        }
    },

    "sales": {
        "order_status": {
            "description": "Recorded status of a sales order line.",
            "values": {
                "Delivered": "Delivered order line",
                "Returned": "Returned order line",
                "Cancelled": "Cancelled order line"
            }
        },
        "return_reason": {
            "description": "Recorded reason associated with a returned order line.",
            "values": {
                "Changed mind": "Customer changed their mind",
                "Defective on arrival": "Product was defective on arrival",
                "Damaged in transit": "Product was damaged during transit",
                "Not as described": "Product did not match its description",
                "Found cheaper elsewhere": "Customer found the product cheaper elsewhere",
                "Wrong item shipped": "Incorrect item was shipped",
                "Late delivery": "Delivery was late"
            },
            "null_meaning": (
                "No return reason recorded. "
                "Do not interpret NULL as a return reason."
            )
        }
    },

    "vendors": {
        "category_focus": {
            "description": (
                "Product category that the vendor focuses on. "
                "Canonical values are lowercase and align with products.category."
            ),
            "values": {
                "cooling": "Cooling products",
                "heating": "Heating products",
                "home_care": "Home care products",
                "kitchen": "Kitchen products",
                "personal_care": "Personal care products",
                "water": "Water products"
            }
        },
        "country": {
            "description": "Vendor country.",
            "values": {
                "China": "China",
                "India": "India",
                "Japan": "Japan"
            }
        }
    },

    "reorder_recommendation": {
        "reason_code": {
            "description": (
                "System-generated reason code associated with "
                "a replenishment recommendation."
            ),
            "values": {
                "capacity_hold": "Recommendation held due to a capacity-related constraint.",
                "critical_stock": "Critical stock condition.",
                "discontinued_no_replenishment": "Product is discontinued and should not be replenished.",
                "no_action": "No replenishment action recommended.",
                "overstock_hold": "Recommendation held due to an overstock condition.",
                "replenish": "Replenishment recommended."
            },
            "note": (
                "Descriptions are interpretations of observed labels. "
                "Confirm against recommendation-generation logic before "
                "treating them as authoritative business rules."
            )
        }
    },

    "vw_future_forecast_calendar": {
        "promo_event": {
            "description": "Promotional event associated with a future forecast week.",
            "values": {
                "Republic Day Sale": "Republic Day promotional event",
                "Winter Clearance": "Winter clearance promotional event"
            },
            "null_meaning": (
                "No event label is recorded. Do not assume NULL means "
                "a confirmed absence of promotion without validating "
                "the source logic."
            )
        }
    }
}


# Alternative user-facing labels mapped to canonical database values.
# SQL generation must use the mapped value, not the user's wording.

CATEGORY_VALUE_ALIASES = {

    "products.category": {
        "cooling": "cooling",
        "cooling products": "cooling",
        "heating": "heating",
        "heating products": "heating",
        "home care": "home_care",
        "homecare": "home_care",
        "home_care": "home_care",
        "home care products": "home_care",
        "kitchen": "kitchen",
        "kitchen products": "kitchen",
        "personal care": "personal_care",
        "personalcare": "personal_care",
        "personal_care": "personal_care",
        "personal care products": "personal_care",
        "water": "water",
        "water products": "water"
    },

    "vendors.category_focus": {
        "cooling": "cooling",
        "cooling products": "cooling",
        "heating": "heating",
        "heating products": "heating",
        "home care": "home_care",
        "homecare": "home_care",
        "home_care": "home_care",
        "home care products": "home_care",
        "kitchen": "kitchen",
        "kitchen products": "kitchen",
        "personal care": "personal_care",
        "personalcare": "personal_care",
        "personal_care": "personal_care",
        "personal care products": "personal_care",
        "water": "water",
        "water products": "water"
    }
}


# Both columns should use the same canonical category vocabulary.

CATEGORY_ALIGNMENT = {
    "cooling": "cooling",
    "heating": "heating",
    "home_care": "home_care",
    "kitchen": "kitchen",
    "personal_care": "personal_care",
    "water": "water"
}
