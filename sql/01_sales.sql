USE bharatbi;

-- 1A. Headline KPIs
SELECT ROUND(SUM(item_revenue) / 1e7, 2)                        AS revenue_crore,
       COUNT(DISTINCT order_id)                                 AS orders,
       COUNT(DISTINCT customer_id)                              AS customers,
       ROUND(SUM(item_revenue) / COUNT(DISTINCT order_id))      AS avg_order_value,
       ROUND(100 * SUM(profit) / SUM(item_revenue), 1)          AS margin_pct
FROM v_sales;

-- 1B. Monthly revenue and growth. LAG() fetches the previous month's value.
WITH monthly AS (
    SELECT month_start, SUM(item_revenue) AS revenue, COUNT(DISTINCT order_id) AS orders
    FROM v_sales
    GROUP BY month_start
)
SELECT month_start, orders,
       ROUND(revenue / 1e7, 2) AS revenue_crore,
       ROUND(100 * (revenue / LAG(revenue) OVER (ORDER BY month_start) - 1), 1) AS growth_pct
FROM monthly
ORDER BY month_start;

-- 1C. Revenue by state, with share of total
SELECT delivery_state,
       ROUND(SUM(item_revenue) / 1e7, 2) AS revenue_crore,
       ROUND(100 * SUM(item_revenue) / SUM(SUM(item_revenue)) OVER (), 1) AS share_pct
FROM v_sales
GROUP BY delivery_state
ORDER BY revenue_crore DESC;

-- 1D. Where orders are lost
SELECT order_status, COUNT(*) AS orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM fact_orders
GROUP BY order_status
ORDER BY orders DESC;
