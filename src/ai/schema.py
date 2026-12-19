"""Builds the description of the database that Gemini sees.

Columns are read live from MySQL, so the prompt never goes out of date.
The business rules are written by hand: they are what makes the SQL correct.
"""
from collections import defaultdict

from src.ai.sql_guard import ALLOWED_TABLES

BUSINESS_RULES = """
Business rules (follow them exactly):
- The data is a SYNTHETIC Indian e-commerce dataset, 1 Jan 2023 to 31 Dec 2025. Money is in Indian rupees.
- "Today" is 1 Jan 2026, so "last month" means December 2025 and "this year" means 2025.
- Revenue = SUM(item_revenue) FROM v_sales. v_sales already contains delivered orders only,
  one row per product line, with year and month_start columns. Use it for all sales questions.
- Never sum fact_orders.final_amount or fact_orders.subtotal after joining fact_order_items:
  that repeats the order total once per item and double-counts revenue.
- Count orders with COUNT(DISTINCT order_id) and customers with COUNT(DISTINCT customer_id).
- Average order value = SUM(item_revenue) / COUNT(DISTINCT order_id).
- Profit margin % = 100 * SUM(profit) / SUM(item_revenue).
- Deliveries: is_late = 1 means it arrived after expected_delivery_date. For any delivery
  question, use only rows WHERE is_reliable = 1 AND is_late IS NOT NULL.
- Reviews and returns: use only rows WHERE is_valid = 1.
- Return rate = order-product pairs with a valid return / order-product pairs from orders whose
  order_status is 'Delivered' or 'Returned' (fact_order_items joined to fact_orders).
- v_rfm has one row per customer: recency_days, frequency, monetary, scores r, f, m and segment
  ('Champions', 'Loyal Customers', 'Potential Loyalists', 'At Risk', 'Hibernating', 'Lost').
"""

SQL_RULES = """
Write ONE MySQL 8 SELECT query that answers the question.
- Only SELECT. Never change data. Use only the tables listed.
- Return at most 100 rows unless the question asks for more.
- Give columns short, clear names with AS.
- Reply with the SQL only, inside a ```sql code block. No explanation.
"""


def build_schema_text(connection) -> str:
    """Describe the allowed tables and their columns, read from information_schema."""
    cursor = connection.cursor()
    cursor.execute("""
        SELECT table_name, column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = DATABASE()
        ORDER BY table_name, ordinal_position""")
    columns = defaultdict(list)
    for table, column, data_type in cursor.fetchall():
        if table.lower() in ALLOWED_TABLES:
            columns[table].append(f"{column} {data_type}")
    lines = ["Tables (MySQL database 'bharatbi'):"]
    lines += [f"- {table}({', '.join(cols)})" for table, cols in sorted(columns.items())]
    return "\n".join(lines) + "\n" + BUSINESS_RULES
