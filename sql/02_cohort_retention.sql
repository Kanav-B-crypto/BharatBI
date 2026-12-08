USE bharatbi;

-- In MySQL a true condition counts as 1, so SUM(condition) counts matching rows.
-- 2A. Of the customers who first bought in a month, what % bought again 1, 2, 3 months later?
WITH first_purchase AS (                 -- step 1: each customer's first month
    SELECT customer_id, MIN(month_start) AS cohort_month
    FROM v_sales
    GROUP BY customer_id
),
activity AS (                            -- step 2: every month each customer was active
    SELECT DISTINCT f.customer_id, f.cohort_month,
           TIMESTAMPDIFF(MONTH, f.cohort_month, s.month_start) AS month_no
    FROM v_sales s
    JOIN first_purchase f USING (customer_id)
)
SELECT cohort_month,                     -- step 3: count and divide
       SUM(month_no = 0) AS customers,
       ROUND(100 * SUM(month_no = 1) / SUM(month_no = 0), 1) AS m1_pct,
       ROUND(100 * SUM(month_no = 2) / SUM(month_no = 0), 1) AS m2_pct,
       ROUND(100 * SUM(month_no = 3) / SUM(month_no = 0), 1) AS m3_pct
FROM activity
WHERE cohort_month <= '2025-09-01'  -- later cohorts have not had 3 full months yet
GROUP BY cohort_month
ORDER BY cohort_month;

-- 2B. Repeat purchase rate
SELECT COUNT(*) AS customers,
       SUM(orders >= 2) AS repeat_customers,
       ROUND(100.0 * SUM(orders >= 2) / COUNT(*), 1) AS repeat_pct
FROM (SELECT customer_id, COUNT(DISTINCT order_id) AS orders FROM v_sales GROUP BY customer_id) t;
