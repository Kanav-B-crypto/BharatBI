USE bharatbi;

-- 4A. Category revenue and margin
SELECT category,
       ROUND(SUM(item_revenue) / 1e7, 2) AS revenue_crore,
       ROUND(100 * SUM(item_revenue) / SUM(SUM(item_revenue)) OVER (), 1) AS share_pct,
       ROUND(100 * SUM(profit) / SUM(item_revenue), 1) AS margin_pct
FROM v_sales
GROUP BY category
ORDER BY revenue_crore DESC;

-- 4B. What discounts do to profit
SELECT CASE WHEN discount_pct < 5  THEN '1. under 5%'
            WHEN discount_pct < 15 THEN '2. 5-15%'
            WHEN discount_pct < 25 THEN '3. 15-25%'
            ELSE '4. 25% and above' END AS discount_band,
       COUNT(*) AS sales_lines,
       ROUND(SUM(item_revenue) / 1e7, 2) AS revenue_crore,
       ROUND(SUM(profit) / 1e7, 2) AS profit_crore,
       ROUND(100 * SUM(profit) / SUM(item_revenue), 1) AS margin_pct
FROM v_sales
GROUP BY 1
ORDER BY 1;

-- 4C. Top 3 products in each category
SELECT category, product_name, revenue_lakh, rnk
FROM (
    SELECT category, product_id, product_name,
           ROUND(SUM(item_revenue) / 1e5, 1) AS revenue_lakh,
           RANK() OVER (PARTITION BY category ORDER BY SUM(item_revenue) DESC) AS rnk
    FROM v_sales
    GROUP BY category, product_id, product_name
) ranked
WHERE rnk <= 3
ORDER BY category, rnk;

-- 4D. Return request rate by category. Both sides are reduced to one row per
--     order + product first, so the join cannot multiply rows.
WITH sold AS (
    SELECT DISTINCT i.order_id, i.product_id
    FROM fact_order_items i
    JOIN fact_orders o USING (order_id)
    WHERE o.order_status IN ('Delivered', 'Returned')
),
returned AS (
    SELECT DISTINCT order_id, product_id FROM fact_returns WHERE is_valid
)
SELECT p.category, COUNT(*) AS products_sold, COUNT(r.order_id) AS return_requests,
       ROUND(100.0 * COUNT(r.order_id) / COUNT(*), 1) AS return_rate_pct
FROM sold s
JOIN dim_product p USING (product_id)
LEFT JOIN returned r ON r.order_id = s.order_id AND r.product_id = s.product_id
GROUP BY p.category
ORDER BY return_rate_pct DESC;
