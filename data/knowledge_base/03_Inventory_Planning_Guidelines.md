# Inventory Planning Guidelines
**Version:** 4.1 | **Effective:** 1 June 2025 | **Owner:** Supply Chain Planning

## 1. Planning cadence
Demand forecasts are reviewed weekly (Monday). Replenishment is reviewed weekly per SKU per warehouse.

## 2. ABC classification and service-level targets
Classification is on trailing-12-month net revenue: **A** = SKUs making up the first 80% of cumulative revenue, **B** = next 15%, **C** = remaining 5%.
| Class | Cycle service level | Target days of inventory (DOI) |
|---|---|---|
| A | 97% | 30–45 |
| B | 95% | 45–60 |
| C | 90% | 60–75 |

## 3. Reorder point and safety stock
- Safety stock = z × σ(weekly demand error) × √(lead time in weeks), where z is from the cycle service level (97% → 1.88, 95% → 1.65, 90% → 1.28).
- Reorder point = (average daily forecast demand × lead time in days) + safety stock.
- **Use the observed (actual) vendor lead time, not the contracted one, when actual exceeds contracted by more than 10%.**
- Order-up-to level = reorder point + forecast demand for the review cycle (default 21 days).

## 4. Overstock and understock thresholds
- **Overstock:** DOI above **90 days**. DOI above **120 days** triggers a clearance review.
- **Critical:** DOI below **7 days**.
- DOI = on-hand units ÷ average daily demand over the last 28 days.

## 5. Warehouse capacity
- When a warehouse's utilisation (on-hand units ÷ capacity units) exceeds **90%**, replenishment of non-promotional SKUs is placed on **hold** and the planner must submit a rebalancing plan (inter-warehouse transfer or clearance) within 5 working days.

## 6. Seasonal build
- Pre-season build is permitted up to **6 weeks** of forecast demand.
- Cooling: build window starts 1 February. Heating and air purifiers: build window starts 1 September.

## 7. Demand signal hygiene
- Sales during stockout weeks understate true demand; planners must adjust history for stockout days before forecasting.
- Promotional weeks are forecast separately using the promotion calendar.

## 8. Lifecycle
- **New products:** forecast by analogy to a comparable SKU in the same category for the first 8 weeks.
- **Discontinued products:** no replenishment after the discontinuation date; a sell-through plan is agreed within 90 days.

## 9. Cost parameters
- Standard inventory holding cost: **18% of unit cost per year** (warehouse-specific rates are in the warehouse master).
