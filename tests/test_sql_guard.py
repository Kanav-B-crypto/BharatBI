"""Run with:  python -m pytest tests"""
import pytest

from src.ai.sql_guard import UnsafeSQLError, validate_sql

SAFE = [
    "SELECT SUM(item_revenue) FROM v_sales",
    "select category, sum(item_revenue) as revenue from v_sales group by category;",
    "WITH t AS (SELECT customer_id FROM v_sales) SELECT COUNT(*) FROM t",
    "SELECT DATE_FORMAT(order_date, '%Y-%m') AS m, COUNT(*) FROM v_sales GROUP BY m",
    "SELECT segment FROM v_rfm UNION SELECT category FROM dim_product",
    "SELECT o.order_id FROM fact_orders o JOIN fact_deliveries d ON d.order_id = o.order_id",
    "SELECT * FROM bharatbi.v_sales LIMIT 5",
    "SELECT 1 -- a comment; DROP TABLE x",
]

UNSAFE = [
    "DROP TABLE fact_orders",
    "DELETE FROM fact_orders",
    "UPDATE fact_orders SET final_amount = 0",
    "INSERT INTO dim_date VALUES (1)",
    "ALTER TABLE fact_orders ADD x INT",
    "TRUNCATE TABLE fact_orders",
    "CREATE TABLE x (a INT)",
    "SELECT 1; DROP TABLE fact_orders",
    "SELECT * FROM mysql.user",
    "SELECT * FROM information_schema.tables",
    "SELECT * FROM secret_table",
    "SELECT * INTO OUTFILE '/tmp/x.csv' FROM v_sales",
    "SELECT SLEEP(10)",
    "SELECT BENCHMARK(1000000, MD5('a'))",
    "SELECT LOAD_FILE('/etc/passwd')",
    "SELECT 1 /*!50000 , (SELECT 1) */",
    "GRANT ALL ON *.* TO 'x'@'%'",
    "SHOW TABLES",
    "SET GLOBAL max_connections = 1",
    "",
]


@pytest.mark.parametrize("sql", SAFE)
def test_safe_queries_pass(sql):
    assert validate_sql(sql)


@pytest.mark.parametrize("sql", UNSAFE)
def test_unsafe_queries_are_refused(sql):
    with pytest.raises(UnsafeSQLError):
        validate_sql(sql)
