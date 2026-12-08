USE bharatbi;

-- In MySQL a true condition counts as 1, so SUM(condition) counts matching rows.
-- Late = actual delivery date is after the expected delivery date.
-- 5A. Overall
SELECT COUNT(*) AS deliveries,
       ROUND(AVG(DATEDIFF(actual_delivery_date, dispatch_date)), 1) AS avg_days,
       ROUND(100.0 * SUM(is_late) / COUNT(*), 1) AS late_pct
FROM fact_deliveries
WHERE is_late IS NOT NULL AND is_reliable;

-- 5B. By shipping method
SELECT shipping_method, COUNT(*) AS deliveries,
       ROUND(AVG(DATEDIFF(actual_delivery_date, dispatch_date)), 1) AS avg_days,
       ROUND(100.0 * SUM(is_late) / COUNT(*), 1) AS late_pct
FROM fact_deliveries
WHERE is_late IS NOT NULL AND is_reliable
GROUP BY shipping_method
ORDER BY late_pct DESC;

-- 5C. By state
SELECT o.delivery_state, COUNT(*) AS deliveries,
       ROUND(100.0 * SUM(d.is_late) / COUNT(*), 1) AS late_pct
FROM fact_deliveries d
JOIN fact_orders o USING (order_id)
WHERE d.is_late IS NOT NULL AND d.is_reliable
GROUP BY o.delivery_state
ORDER BY late_pct DESC;

-- 5D. Ratings for late and on-time orders (an association, not proof of cause)
SELECT CASE WHEN d.is_late THEN 'Late' ELSE 'On time' END AS delivery,
       COUNT(*) AS reviews,
       ROUND(AVG(v.rating), 2) AS avg_rating,
       ROUND(100.0 * SUM(v.rating <= 2) / COUNT(*), 1) AS low_rating_pct
FROM fact_reviews v
JOIN fact_deliveries d USING (order_id)
WHERE v.is_valid AND d.is_reliable
GROUP BY d.is_late;
