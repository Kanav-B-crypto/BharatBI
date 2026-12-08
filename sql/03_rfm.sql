USE bharatbi;

-- RFM segmentation. "Today" is 1 Jan 2026, the day after the data ends.
WITH rfm AS (                            -- step 1: three numbers per customer
    SELECT customer_id,
           DATEDIFF('2026-01-01', MAX(order_date)) AS recency_days,
           COUNT(DISTINCT order_id)            AS frequency,
           SUM(item_revenue)                   AS monetary
    FROM v_sales
    GROUP BY customer_id
),
scored AS (                              -- step 2: scores 1 (worst) to 5 (best)
    SELECT *,
           NTILE(5) OVER (ORDER BY recency_days DESC, customer_id) AS r,
           -- Fixed cut-offs for F: thousands of customers share the same order count,
           -- and NTILE would put identical customers into different groups.
           CASE WHEN frequency >= 7 THEN 5 WHEN frequency >= 5 THEN 4
                WHEN frequency >= 3 THEN 3 WHEN frequency  = 2 THEN 2 ELSE 1 END AS f,
           NTILE(5) OVER (ORDER BY monetary, customer_id) AS m
    FROM rfm
),
segmented AS (                           -- step 3: first matching rule wins
    SELECT *,
           CASE WHEN r >= 4 AND f >= 4 AND m >= 4 THEN 'Champions'
                WHEN r >= 3 AND f >= 3            THEN 'Loyal Customers'
                WHEN r >= 3                       THEN 'Potential Loyalists'
                WHEN f >= 3                       THEN 'At Risk'
                WHEN r = 2                        THEN 'Hibernating'
                ELSE 'Lost' END AS segment
    FROM scored
)
SELECT segment,
       COUNT(*)                                                    AS customers,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)          AS customer_pct,
       ROUND(100 * SUM(monetary) / SUM(SUM(monetary)) OVER (), 1)  AS revenue_pct,
       ROUND(AVG(recency_days))                                    AS avg_recency_days,
       ROUND(AVG(frequency), 1)                                    AS avg_orders,
       ROUND(AVG(monetary))                                        AS avg_spend
FROM segmented
GROUP BY segment
ORDER BY revenue_pct DESC;
