-- Q1. Net revenue by product category and quarter for 2025

SELECT
    p.category,
    EXTRACT(QUARTER FROM s.order_date) AS quarter,
    ROUND(SUM(s.quantity * s.unit_price_inr), 2) AS net_revenue_inr
FROM cleaned.sales s
JOIN cleaned.products p
    ON s.product_id = p.product_id
WHERE s.order_status = 'Delivered'
  AND s.order_date BETWEEN DATE '2025-01-01' AND DATE '2025-12-28'
GROUP BY p.category, EXTRACT(QUARTER FROM s.order_date)
ORDER BY p.category, quarter;


 -- Q2. Top 5 customers by 2025 net revenue and share of total
 
WITH customer_revenue AS (
    SELECT
        c.customer_id,
        c.customer_name,
        SUM(s.quantity * s.unit_price_inr) AS revenue
    FROM cleaned.sales s
    JOIN cleaned.customers c
        ON s.customer_id = c.customer_id
    WHERE s.order_status = 'Delivered'
      AND s.order_date BETWEEN DATE '2025-01-01' AND DATE '2025-12-28'
    GROUP BY c.customer_id, c.customer_name
),
total_revenue AS (
    SELECT SUM(revenue) AS total_revenue
    FROM customer_revenue
)
SELECT
    cr.customer_id,
    cr.customer_name,
    ROUND(cr.revenue, 2) AS net_revenue_inr,
    ROUND(cr.revenue * 100.0 / NULLIF(tr.total_revenue, 0), 2) AS revenue_share_pct
FROM customer_revenue cr
CROSS JOIN total_revenue tr
ORDER BY cr.revenue DESC
LIMIT 5;


 -- Q3. Monthly net revenue by customer region, MoM growth,
--     largest drop and December partial-month flag
 
WITH monthly_revenue AS (
    SELECT
        c.region,
        EXTRACT(MONTH FROM s.order_date)::int AS month,
        SUM(s.quantity * s.unit_price_inr) AS revenue
    FROM cleaned.sales s
    JOIN cleaned.customers c
        ON s.customer_id = c.customer_id
    WHERE s.order_status = 'Delivered'
      AND s.order_date BETWEEN DATE '2025-01-01' AND DATE '2025-12-28'
    GROUP BY c.region, EXTRACT(MONTH FROM s.order_date)
),
monthly_growth AS (
    SELECT
        region,
        month,
        revenue,
        ROUND(
            (revenue - LAG(revenue) OVER (
                PARTITION BY region ORDER BY month
            )) * 100.0
            / NULLIF(LAG(revenue) OVER (
                PARTITION BY region ORDER BY month
            ), 0),
            2
        ) AS mom_growth_pct
    FROM monthly_revenue
)
SELECT
    region,
    month,
    ROUND(revenue, 2) AS net_revenue_inr,
    mom_growth_pct,
    CASE WHEN month = 12 THEN 'PARTIAL MONTH (1-28 DEC)' ELSE 'FULL MONTH' END AS period_flag,
    CASE
        WHEN mom_growth_pct < 0
         AND mom_growth_pct = MIN(mom_growth_pct) FILTER (
             WHERE mom_growth_pct < 0
         ) OVER ()
        THEN 'LARGEST DROP'
        ELSE ''
    END AS drop_flag
FROM monthly_growth
ORDER BY region, month;


 -- Q4. Stockout rate per warehouse in 2025; rank warehouses
 
WITH warehouse_stockouts AS (
    SELECT
        w.warehouse_name,
        COUNT(*) AS sku_week_count,
        COUNT(*) FILTER (WHERE i.stockout_days > 0) AS stockout_sku_weeks
    FROM cleaned.inventory i
    JOIN cleaned.warehouses w
        ON i.warehouse_id = w.warehouse_id
    WHERE i.snapshot_date BETWEEN DATE '2025-01-01' AND DATE '2025-12-28'
    GROUP BY w.warehouse_id, w.warehouse_name
)
SELECT
    warehouse_name,
    ROUND(stockout_sku_weeks * 100.0 / NULLIF(sku_week_count, 0), 2) AS stockout_rate_pct,
    stockout_sku_weeks,
    sku_week_count,
    RANK() OVER (
        ORDER BY stockout_sku_weeks * 1.0 / NULLIF(sku_week_count, 0) DESC
    ) AS warehouse_rank
FROM warehouse_stockouts
ORDER BY warehouse_rank;


 -- Q5. Product return rate from 1 Oct to 28 Dec 2025;
--     products above twice the company-wide return rate
 
WITH product_returns AS (
    SELECT
        p.product_id,
        p.product_name,
        SUM(CASE WHEN s.order_status = 'Returned' THEN s.quantity ELSE 0 END) AS returned_units,
        SUM(CASE WHEN s.order_status IN ('Delivered', 'Returned') THEN s.quantity ELSE 0 END) AS total_units
    FROM cleaned.sales s
    JOIN cleaned.products p
        ON s.product_id = p.product_id
    WHERE s.order_date BETWEEN DATE '2025-10-01' AND DATE '2025-12-28'
      AND s.order_status IN ('Delivered', 'Returned')
    GROUP BY p.product_id, p.product_name
),
company_return_rate AS (
    SELECT
        SUM(returned_units) * 100.0 / NULLIF(SUM(total_units), 0) AS return_rate_pct
    FROM product_returns
)
SELECT
    pr.product_id,
    pr.product_name,
    ROUND(pr.returned_units * 100.0 / NULLIF(pr.total_units, 0), 2) AS return_rate_pct,
    ROUND(crr.return_rate_pct, 2) AS company_return_rate_pct
FROM product_returns pr
CROSS JOIN company_return_rate crr
WHERE pr.returned_units * 100.0 / NULLIF(pr.total_units, 0) > 2 * crr.return_rate_pct
ORDER BY return_rate_pct DESC;


 -- Q6. Days of inventory (DOI) at 28 Dec 2025
--     Includes counts, worst overstock/critical combinations,
--     and combinations with stock but no sales in the last 28 days.
 
-- Q6A. Count overstock and critical SKU-warehouse combinations
WITH sales_28_days AS (
    SELECT
        product_id,
        warehouse_id,
        SUM(quantity) AS shipped_units
    FROM cleaned.sales
    WHERE order_date BETWEEN DATE '2025-12-01' AND DATE '2025-12-28'
      AND order_status IN ('Delivered', 'Returned')
    GROUP BY product_id, warehouse_id
),
doi AS (
    SELECT
        i.product_id,
        i.warehouse_id,
        i.on_hand_units,
        s.shipped_units,
        i.on_hand_units * 28.0 / NULLIF(s.shipped_units, 0) AS doi
    FROM cleaned.inventory i
    JOIN sales_28_days s
        ON i.product_id = s.product_id
       AND i.warehouse_id = s.warehouse_id
    WHERE i.snapshot_date = DATE '2025-12-28'
)
SELECT
    COUNT(*) FILTER (WHERE doi > 90) AS overstock_count,
    COUNT(*) FILTER (WHERE doi < 7) AS critical_count
FROM doi;


-- Q6B. Top 5 overstock offenders
WITH sales_28_days AS (
    SELECT product_id, warehouse_id, SUM(quantity) AS shipped_units
    FROM cleaned.sales
    WHERE order_date BETWEEN DATE '2025-12-01' AND DATE '2025-12-28'
      AND order_status IN ('Delivered', 'Returned')
    GROUP BY product_id, warehouse_id
)
SELECT
    i.product_id,
    i.warehouse_id,
    i.on_hand_units,
    s.shipped_units,
    ROUND(i.on_hand_units * 28.0 / NULLIF(s.shipped_units, 0), 2) AS doi
FROM cleaned.inventory i
JOIN sales_28_days s
    ON i.product_id = s.product_id
   AND i.warehouse_id = s.warehouse_id
WHERE i.snapshot_date = DATE '2025-12-28'
  AND i.on_hand_units * 28.0 / NULLIF(s.shipped_units, 0) > 90
ORDER BY doi DESC
LIMIT 5;


-- Q6C. Top 5 critical inventory offenders
WITH sales_28_days AS (
    SELECT product_id, warehouse_id, SUM(quantity) AS shipped_units
    FROM cleaned.sales
    WHERE order_date BETWEEN DATE '2025-12-01' AND DATE '2025-12-28'
      AND order_status IN ('Delivered', 'Returned')
    GROUP BY product_id, warehouse_id
)
SELECT
    i.product_id,
    i.warehouse_id,
    i.on_hand_units,
    s.shipped_units,
    ROUND(i.on_hand_units * 28.0 / NULLIF(s.shipped_units, 0), 2) AS doi
FROM cleaned.inventory i
JOIN sales_28_days s
    ON i.product_id = s.product_id
   AND i.warehouse_id = s.warehouse_id
WHERE i.snapshot_date = DATE '2025-12-28'
  AND i.on_hand_units * 28.0 / NULLIF(s.shipped_units, 0) < 7
ORDER BY doi ASC
LIMIT 5;


-- Q6D. List combinations with stock but no sales in the last 28 days
WITH sales_28_days AS (
    SELECT product_id, warehouse_id
    FROM cleaned.sales
    WHERE order_date BETWEEN DATE '2025-12-01' AND DATE '2025-12-28'
      AND order_status IN ('Delivered', 'Returned')
    GROUP BY product_id, warehouse_id
)
SELECT
    i.product_id,
    i.warehouse_id,
    i.on_hand_units
FROM cleaned.inventory i
LEFT JOIN sales_28_days s
    ON i.product_id = s.product_id
   AND i.warehouse_id = s.warehouse_id
WHERE i.snapshot_date = DATE '2025-12-28'
  AND i.on_hand_units > 0
  AND s.product_id IS NULL
ORDER BY i.on_hand_units DESC;


-- Q6E. Count combinations with stock but no sales in the last 28 days
WITH sales_28_days AS (
    SELECT product_id, warehouse_id
    FROM cleaned.sales
    WHERE order_date BETWEEN DATE '2025-12-01' AND DATE '2025-12-28'
      AND order_status IN ('Delivered', 'Returned')
    GROUP BY product_id, warehouse_id
)
SELECT COUNT(*) AS stock_without_sales_count
FROM cleaned.inventory i
LEFT JOIN sales_28_days s
    ON i.product_id = s.product_id
   AND i.warehouse_id = s.warehouse_id
WHERE i.snapshot_date = DATE '2025-12-28'
  AND i.on_hand_units > 0
  AND s.product_id IS NULL;


 -- Q7. ABC classification by 2025 net revenue
 
-- Q7A. Count SKUs in each ABC class
WITH sku_revenue AS (
    SELECT
        p.product_id,
        COALESCE(SUM(s.quantity * s.unit_price_inr), 0) AS revenue
    FROM cleaned.products p
    LEFT JOIN cleaned.sales s
        ON p.product_id = s.product_id
       AND s.order_status = 'Delivered'
       AND s.order_date BETWEEN DATE '2025-01-01' AND DATE '2025-12-28'
    GROUP BY p.product_id
),
abc AS (
    SELECT
        product_id,
        CASE
            WHEN COALESCE(
                SUM(revenue) OVER (
                    ORDER BY revenue DESC, product_id
                    ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
                ), 0
            ) / NULLIF(SUM(revenue) OVER (), 0) < 0.80 THEN 'A'
            WHEN COALESCE(
                SUM(revenue) OVER (
                    ORDER BY revenue DESC, product_id
                    ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
                ), 0
            ) / NULLIF(SUM(revenue) OVER (), 0) < 0.95 THEN 'B'
            ELSE 'C'
        END AS abc_class
    FROM sku_revenue
)
SELECT
    abc_class,
    COUNT(*) AS sku_count
FROM abc
GROUP BY abc_class
ORDER BY abc_class;


-- Q7B. List all Class A SKUs
WITH sku_revenue AS (
    SELECT
        p.product_id,
        p.product_name,
        COALESCE(SUM(s.quantity * s.unit_price_inr), 0) AS revenue
    FROM cleaned.products p
    LEFT JOIN cleaned.sales s
        ON p.product_id = s.product_id
       AND s.order_status = 'Delivered'
       AND s.order_date BETWEEN DATE '2025-01-01' AND DATE '2025-12-28'
    GROUP BY p.product_id, p.product_name
),
abc AS (
    SELECT
        *,
        SUM(revenue) OVER (
            ORDER BY revenue DESC, product_id
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS cumulative_revenue,
        SUM(revenue) OVER () AS total_revenue
    FROM sku_revenue
)
SELECT
    product_id,
    product_name,
    ROUND(revenue, 2) AS net_revenue_inr,
    ROUND(cumulative_revenue * 100.0 / NULLIF(total_revenue, 0), 2) AS cumulative_revenue_pct
FROM abc
WHERE (cumulative_revenue - revenue) / NULLIF(total_revenue, 0) < 0.80
ORDER BY revenue DESC;


 -- Q8. Vendor lead-time gap and stockout SKU-warehouse-weeks
 
WITH vendor_stockouts AS (
    SELECT
        p.vendor_id,
        COUNT(*) AS stockout_sku_warehouse_weeks
    FROM cleaned.inventory i
    JOIN cleaned.products p
        ON i.product_id = p.product_id
    WHERE i.snapshot_date BETWEEN DATE '2025-10-01' AND DATE '2025-12-28'
      AND i.stockout_days > 0
    GROUP BY p.vendor_id
)
SELECT
    v.vendor_id,
    v.vendor_name,
    v.contracted_lead_time_days,
    v.avg_actual_lead_time_2025,
    ROUND(
        (v.avg_actual_lead_time_2025 - v.contracted_lead_time_days)
        * 100.0 / NULLIF(v.contracted_lead_time_days, 0),
        2
    ) AS lead_time_gap_pct,
    COALESCE(s.stockout_sku_warehouse_weeks, 0) AS stockout_sku_warehouse_weeks,
    v.reported_on_time_pct,
    RANK() OVER (
        ORDER BY COALESCE(s.stockout_sku_warehouse_weeks, 0) DESC
    ) AS vendor_rank
FROM cleaned.vendors v
LEFT JOIN vendor_stockouts s
    ON v.vendor_id = s.vendor_id
ORDER BY vendor_rank;


 -- Q9. Warehouse utilisation at 28 Dec 2025 and 12 weeks earlier
 
-- Q9A. Utilisation at the last snapshot: 28 Dec 2025
SELECT
    w.warehouse_name,
    SUM(i.on_hand_units) AS total_stock,
    w.capacity_units,
    ROUND(SUM(i.on_hand_units) * 100.0 / NULLIF(w.capacity_units, 0), 2) AS utilisation_pct
FROM cleaned.inventory i
JOIN cleaned.warehouses w
    ON i.warehouse_id = w.warehouse_id
WHERE i.snapshot_date = DATE '2025-12-28'
GROUP BY w.warehouse_id, w.warehouse_name, w.capacity_units
HAVING SUM(i.on_hand_units) * 100.0 / NULLIF(w.capacity_units, 0) > 90
ORDER BY utilisation_pct DESC;


-- Q9B. Utilisation 12 weeks earlier: 5 Oct 2025
SELECT
    w.warehouse_name,
    SUM(i.on_hand_units) AS total_stock,
    w.capacity_units,
    ROUND(SUM(i.on_hand_units) * 100.0 / NULLIF(w.capacity_units, 0), 2) AS utilisation_pct
FROM cleaned.inventory i
JOIN cleaned.warehouses w
    ON i.warehouse_id = w.warehouse_id
WHERE i.snapshot_date = DATE '2025-10-05'
GROUP BY w.warehouse_id, w.warehouse_name, w.capacity_units
HAVING SUM(i.on_hand_units) * 100.0 / NULLIF(w.capacity_units, 0) > 90
ORDER BY utilisation_pct DESC;


 -- Q10. Customers with H1 2025 revenue but no orders of any
--      status in Q4 2025; count, revenue at risk and top 5
 
-- Q10A. Count customers and total H1 revenue at risk
WITH h1_revenue AS (
    SELECT
        customer_id,
        SUM(quantity * unit_price_inr) AS revenue
    FROM cleaned.sales
    WHERE order_status = 'Delivered'
      AND order_date BETWEEN DATE '2025-01-01' AND DATE '2025-06-30'
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS customers_at_risk,
    ROUND(SUM(h.revenue), 2) AS total_h1_revenue_at_risk_inr
FROM h1_revenue h
WHERE NOT EXISTS (
    SELECT 1
    FROM cleaned.sales s
    WHERE s.customer_id = h.customer_id
      AND s.order_date BETWEEN DATE '2025-10-01' AND DATE '2025-12-28'
);


-- Q10B. Top 5 customers by H1 revenue among those with no Q4 orders
WITH h1_revenue AS (
    SELECT
        customer_id,
        SUM(quantity * unit_price_inr) AS revenue
    FROM cleaned.sales
    WHERE order_status = 'Delivered'
      AND order_date BETWEEN DATE '2025-01-01' AND DATE '2025-06-30'
    GROUP BY customer_id
)
SELECT
    h.customer_id,
    c.customer_name,
    ROUND(h.revenue, 2) AS h1_revenue_inr
FROM h1_revenue h
JOIN cleaned.customers c
    ON h.customer_id = c.customer_id
WHERE NOT EXISTS (
    SELECT 1
    FROM cleaned.sales s
    WHERE s.customer_id = h.customer_id
      AND s.order_date BETWEEN DATE '2025-10-01' AND DATE '2025-12-28'
)
ORDER BY h.revenue DESC
LIMIT 5;
