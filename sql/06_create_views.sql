CREATE OR REPLACE VIEW cleaned.vw_backtest_origins AS
 SELECT fold_id,
    training_cutoff
   FROM ( VALUES (1,'2025-02-24'::date), (2,'2025-04-07'::date), (3,'2025-05-19'::date), (4,'2025-06-30'::date), (5,'2025-08-11'::date), (6,'2025-09-22'::date), (7,'2025-10-27'::date)) t(fold_id, training_cutoff);


CREATE OR REPLACE VIEW cleaned.vw_weekly_sku_sales AS
 WITH weeks AS (
         SELECT (generate_series(('2024-01-01'::date)::timestamp with time zone, ('2025-12-22'::date)::timestamp with time zone, '7 days'::interval))::date AS week_start
        ), sku_weeks AS (
         SELECT w.week_start,
            p_1.product_id
           FROM (weeks w
             CROSS JOIN cleaned.products p_1)
        ), weekly_sales AS (
         SELECT (date_trunc('week'::text, (sales.order_date)::timestamp with time zone))::date AS week_start,
            sales.product_id,
            sum(
                CASE
                    WHEN (sales.order_status = ANY (ARRAY['Delivered'::text, 'Returned'::text])) THEN sales.quantity
                    ELSE (0)::bigint
                END) AS shipped_units,
            sum(
                CASE
                    WHEN (sales.order_status = 'Delivered'::text) THEN ((sales.quantity)::numeric * sales.unit_price_inr)
                    ELSE (0)::numeric
                END) AS net_revenue
           FROM cleaned.sales
          GROUP BY ((date_trunc('week'::text, (sales.order_date)::timestamp with time zone))::date), sales.product_id
        ), weekly_inventory AS (
         SELECT (inventory.snapshot_date - 6) AS week_start,
            inventory.product_id,
            sum(inventory.stockout_days) AS stockout_days
           FROM cleaned.inventory
          GROUP BY inventory.snapshot_date, inventory.product_id
        ), promotion_dates AS (
            SELECT DISTINCT
                sales.product_id,
                sales.order_date AS promo_date
            FROM cleaned.sales
            WHERE sales.promo_flag = 1
        ),

            weekly_promotions AS (
                SELECT
                    date_trunc('week', promo_date)::date AS week_start,
                    product_id,
                    COUNT(*) AS promo_days
                FROM promotion_dates
                GROUP BY
                    date_trunc('week', promo_date)::date,
                    product_id
            )
 SELECT sw.week_start,
    sw.product_id,
    COALESCE(s.shipped_units, (0)::numeric) AS shipped_units,
    COALESCE(s.net_revenue, (0)::numeric) AS net_revenue,
    COALESCE(i.stockout_days, (0)::numeric) AS stockout_days,
    COALESCE(p.promo_days, (0)::bigint) AS promo_days
   FROM (((sku_weeks sw
     LEFT JOIN weekly_sales s ON (((sw.week_start = s.week_start) AND (sw.product_id = s.product_id))))
     LEFT JOIN weekly_inventory i ON (((sw.week_start = i.week_start) AND (sw.product_id = i.product_id))))
     LEFT JOIN weekly_promotions p ON ((sw.week_start = p.week_start)) AND ((sw.product_id = p.product_id)));




CREATE OR REPLACE VIEW cleaned.vw_forecasting_history AS
 SELECT v.week_start,
    v.product_id,
    v.shipped_units,
    v.net_revenue,
    v.stockout_days,
        CASE
            WHEN (v.stockout_days > (0)::numeric) THEN 1
            ELSE 0
        END AS stockout_flag,
    v.promo_days,
    p.launch_date,
    p.discontinue_date,
    GREATEST(p.launch_date, v.week_start) AS active_period_start,
    LEAST(COALESCE(p.discontinue_date, '2025-12-28'::date), (v.week_start + 6)) AS active_period_end,
    ((LEAST(COALESCE(p.discontinue_date, '2025-12-28'::date), (v.week_start + 6)) - GREATEST(p.launch_date, v.week_start)) + 1) AS active_days_in_week,
        CASE
            WHEN (((LEAST(COALESCE(p.discontinue_date, '2025-12-28'::date), (v.week_start + 6)) - GREATEST(p.launch_date, v.week_start)) + 1) < 7) THEN 1
            ELSE 0
        END AS partial_lifecycle_week
   FROM (cleaned.vw_weekly_sku_sales v
     JOIN cleaned.products p ON ((v.product_id = p.product_id)))
  WHERE (((v.week_start + 6) >= p.launch_date) AND ((p.discontinue_date IS NULL) OR (v.week_start <= p.discontinue_date)));




CREATE OR REPLACE VIEW cleaned.vw_forecast_features AS
 SELECT week_start,
    product_id,
    shipped_units,
    lag(shipped_units, 1) OVER sku_window AS lag_1,
    lag(shipped_units, 4) OVER sku_window AS lag_4,
    lag(shipped_units, 52) OVER sku_window AS lag_52,
    avg(shipped_units) OVER (PARTITION BY product_id ORDER BY week_start ROWS BETWEEN 4 PRECEDING AND 1 PRECEDING) AS rolling_avg_4,
    avg(shipped_units) OVER (PARTITION BY product_id ORDER BY week_start ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING) AS rolling_avg_8,
    avg(shipped_units) OVER (PARTITION BY product_id ORDER BY week_start ROWS BETWEEN 13 PRECEDING AND 1 PRECEDING) AS rolling_avg_13,
    (EXTRACT(month FROM week_start))::integer AS month,
    (EXTRACT(week FROM week_start))::integer AS week_of_year,
    promo_days,
    launch_date,
    discontinue_date,
    active_days_in_week,
    (floor((((week_start - launch_date))::numeric / 7.0)))::integer AS product_age_weeks,
    stockout_days,
    stockout_flag
   FROM cleaned.vw_forecasting_history
  WINDOW sku_window AS (PARTITION BY product_id ORDER BY week_start);



CREATE OR REPLACE VIEW cleaned.vw_future_forecast_calendar AS
 WITH forecast_weeks AS (
         SELECT (generate_series(('2025-12-29'::date)::timestamp with time zone, ('2026-02-16'::date)::timestamp with time zone, '7 days'::interval))::date AS week_start
        ), sku_weeks AS (
         SELECT w.week_start,
            (w.week_start + 6) AS week_end,
            p.product_id,
            p.launch_date,
            p.discontinue_date
           FROM (forecast_weeks w
             CROSS JOIN cleaned.products p)
        ), calendar AS (
         SELECT sku_weeks.week_start,
            sku_weeks.week_end,
            sku_weeks.product_id,
            sku_weeks.launch_date,
            sku_weeks.discontinue_date,
                CASE
                    WHEN ((sku_weeks.week_start <= '2026-01-26'::date) AND (sku_weeks.week_end >= '2026-01-20'::date)) THEN 'Republic Day Sale'::text
                    WHEN ((sku_weeks.week_start <= '2026-02-15'::date) AND (sku_weeks.week_end >= '2026-02-06'::date)) THEN 'Winter Clearance'::text
                    ELSE NULL::text
                END AS promo_event,
                CASE
                    WHEN ((sku_weeks.week_start <= '2026-01-26'::date) AND (sku_weeks.week_end >= '2026-01-20'::date)) THEN 1.40
                    WHEN ((sku_weeks.week_start <= '2026-02-15'::date) AND (sku_weeks.week_end >= '2026-02-06'::date)) THEN 1.25
                    ELSE 1.00
                END AS guideline_uplift
           FROM sku_weeks
        )
 SELECT week_start,
    product_id,
    (EXTRACT(month FROM week_start))::integer AS month,
    (EXTRACT(week FROM week_start))::integer AS week_of_year,
    promo_event,
        CASE
            WHEN (promo_event = 'Republic Day Sale'::text) THEN ((LEAST(week_end, '2026-01-26'::date) - GREATEST(week_start, '2026-01-20'::date)) + 1)
            WHEN (promo_event = 'Winter Clearance'::text) THEN ((LEAST(week_end, '2026-02-15'::date) - GREATEST(week_start, '2026-02-06'::date)) + 1)
            ELSE 0
        END AS promo_days,
    guideline_uplift,
    launch_date,
    discontinue_date,
        CASE
            WHEN ((launch_date <= week_end) AND ((discontinue_date IS NULL) OR (discontinue_date >= week_start))) THEN true
            ELSE false
        END AS is_active,
        CASE
            WHEN ((launch_date <= week_end) AND ((discontinue_date IS NULL) OR (discontinue_date >= week_start))) THEN ((LEAST(week_end, COALESCE(discontinue_date, week_end)) - GREATEST(week_start, launch_date)) + 1)
            ELSE 0
        END AS active_days_in_week,
        CASE
            WHEN (launch_date <= week_end) THEN (floor(((GREATEST(0, (week_start - launch_date)))::numeric / 7.0)))::integer
            ELSE NULL::integer
        END AS product_age_weeks
   FROM calendar;
