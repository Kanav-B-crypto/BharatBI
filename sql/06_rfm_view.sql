USE bharatbi;

CREATE OR REPLACE VIEW v_rfm AS
WITH rfm AS (
    SELECT customer_id,
           DATEDIFF('2026-01-01', MAX(order_date)) AS recency_days,
           COUNT(DISTINCT order_id)                AS frequency,
           SUM(item_revenue)                       AS monetary
    FROM v_sales
    GROUP BY customer_id
),
scored AS (
    SELECT rfm.*,
           NTILE(5) OVER (ORDER BY recency_days DESC, customer_id) AS r,
           CASE WHEN frequency >= 7 THEN 5 WHEN frequency >= 5 THEN 4
                WHEN frequency >= 3 THEN 3 WHEN frequency  = 2 THEN 2 ELSE 1 END AS f,
           NTILE(5) OVER (ORDER BY monetary, customer_id) AS m
    FROM rfm
)
SELECT customer_id, recency_days, frequency, monetary, r, f, m,
       CASE WHEN r >= 4 AND f >= 4 AND m >= 4 THEN 'Champions'
            WHEN r >= 3 AND f >= 3            THEN 'Loyal Customers'
            WHEN r >= 3                       THEN 'Potential Loyalists'
            WHEN f >= 3                       THEN 'At Risk'
            WHEN r = 2                        THEN 'Hibernating'
            ELSE 'Lost' END AS segment
FROM scored;

SELECT segment, COUNT(*) AS customers FROM v_rfm GROUP BY segment ORDER BY customers DESC;