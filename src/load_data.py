"""ETL: read the CSVs, clean them, load MySQL, then check the result.

Run from the project folder:  python -m src.load_data
"""
import pandas as pd
from pymysql.err import OperationalError

from src.database import PROJECT_ROOT, get_engine

RAW = PROJECT_ROOT / "data" / "raw"


# ---------- EXTRACT ----------
def read(name, dates=()):
    path = RAW / f"{name}.csv"
    if not path.exists():
        raise SystemExit(f"Missing file: {path}\nCopy the Kaggle CSVs into data/raw first.")
    return pd.read_csv(path, parse_dates=list(dates))


# ---------- TRANSFORM ----------
def build_tables():
    customers = read("customers", ["customer_signup_date"])
    products = read("products")
    orders = read("orders", ["order_date"])
    items = read("order_items")
    payments = read("payments")
    shipments = read("shipments", ["dispatch_date", "expected_delivery_date", "actual_delivery_date"])
    returns = read("returns", ["return_date"])
    reviews = read("customer_reviews", ["review_date"])

    # Customers: keep missing ages as NULL (age_group is complete), label missing devices.
    # total_spend, loyalty_tier etc. are dropped: they count cancelled orders as spending.
    customers["age"] = customers["age"].astype("Int64")
    customers["preferred_device"] = customers["preferred_device"].fillna("Unknown")
    customers = customers.rename(columns={"customer_signup_date": "signup_date"})

    # Payments are 1:1 with orders, so merge them. validate= fails loudly if that is ever untrue.
    orders = orders.merge(payments[["order_id", "payment_method", "payment_status"]],
                          on="order_id", how="left", validate="one_to_one")

    items = items.rename(columns={"discount_percentage": "discount_pct"})

    # Deliveries: late = arrived after the promised date. Never delivered = unknown, not "on time".
    delivered = shipments["actual_delivery_date"].notna()
    late = shipments["actual_delivery_date"] > shipments["expected_delivery_date"]
    shipments["is_late"] = late.astype("boolean").where(delivered)
    # The file stops on 31 Dec 2025 and later dates were cut to that day, hiding real delays.
    # The slowest delivery takes 14 days, so the last 14 days cannot be trusted.
    cutoff = orders["order_date"].max() - pd.Timedelta(days=14)
    shipments["is_reliable"] = shipments["dispatch_date"] <= cutoff

    # Returns: you cannot return something that was never delivered. Flag, do not delete.
    status = orders.set_index("order_id")["order_status"]
    returns["is_valid"] = returns["order_id"].map(status).isin(["Delivered", "Returned"])

    # Reviews: sentiment always follows rating in this data, so missing values can be filled.
    from_rating = reviews["rating"].map(
        {1: "Negative", 2: "Negative", 3: "Neutral", 4: "Positive", 5: "Positive"})
    reviews["sentiment"] = reviews["review_sentiment"].fillna(from_rating)
    delivered_on = shipments.set_index("order_id")["actual_delivery_date"]
    reviews["is_valid"] = reviews["review_date"] >= reviews["order_id"].map(delivered_on)

    # Calendar table
    days = pd.DataFrame({"date_day": pd.date_range("2023-01-01", "2025-12-31")})
    d = days["date_day"].dt
    days = days.assign(year=d.year, quarter=d.quarter, month=d.month, month_name=d.strftime("%b"),
                       month_start=d.to_period("M").dt.start_time, is_weekend=d.dayofweek >= 5)

    # Parents first, children after, so foreign keys are always satisfied.
    return {
        "dim_date": days, "dim_customer": customers, "dim_product": products,
        "fact_orders": orders, "fact_order_items": items, "fact_deliveries": shipments,
        "fact_returns": returns, "fact_reviews": reviews,
    }


# ---------- LOAD ----------
def load(cursor, table, df, batch_size=5000):
    """Insert only the columns the table has, 5,000 rows at a time."""
    cursor.execute(f"SHOW COLUMNS FROM {table}")
    columns = [row[0] for row in cursor.fetchall()]
    df = df[columns].copy()
    for column in df.select_dtypes("datetime").columns:
        df[column] = df[column].dt.strftime("%Y-%m-%d")
    df = df.astype(object).where(df.notna(), None)   # missing values become SQL NULL

    sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join(['%s'] * len(columns))})"
    rows = df.values.tolist()
    for start in range(0, len(rows), batch_size):
        cursor.executemany(sql, rows[start:start + batch_size])
    print(f"  {table:<18}{len(df):>9,} rows")


# ---------- CHECK ----------
CHECKS = {
    "Order subtotals match their items": """
        SELECT COUNT(*) FROM fact_orders o
        JOIN (SELECT order_id, SUM(item_revenue) s FROM fact_order_items GROUP BY order_id) i
          USING (order_id)
        WHERE ABS(o.subtotal - i.s) > 0.5""",
    "Every order has at least one item": """
        SELECT COUNT(*) FROM fact_orders o
        WHERE NOT EXISTS (SELECT 1 FROM fact_order_items i WHERE i.order_id = o.order_id)""",
    "Delivered orders have a delivery date": """
        SELECT COUNT(*) FROM fact_orders o LEFT JOIN fact_deliveries d USING (order_id)
        WHERE o.order_status = 'Delivered' AND d.actual_delivery_date IS NULL""",
}


def create_database():
    connection = get_engine(with_database=False).raw_connection()
    try:
        connection.cursor().execute("CREATE DATABASE IF NOT EXISTS bharatbi")
    finally:
        connection.close()


def main():
    print("Cleaning CSVs...")
    tables = build_tables()
    try:
        create_database()
    except OperationalError as error:
        raise SystemExit(f"Could not connect to MySQL. Is it running, and is the password in .env "
                         f"correct?\n{error}")
    connection = get_engine().raw_connection()
    try:
        cursor = connection.cursor()
        print("Creating tables and loading (this can take a minute or two)...")
        schema = (PROJECT_ROOT / "database" / "schema.sql").read_text(encoding="utf-8")
        # Remove comments, then run the statements one by one.
        schema = "\n".join(line.split("--")[0] for line in schema.splitlines())
        for statement in schema.split(";"):
            if statement.strip():
                cursor.execute(statement)
        for name, df in tables.items():
            load(cursor, name, df)
        print("Checking...")
        for name, sql in CHECKS.items():
            cursor.execute(sql)
            bad = cursor.fetchone()[0]
            if bad:
                raise SystemExit(f"  FAIL  {name}: {bad} bad rows. No rows were saved.")
            print(f"  PASS  {name}")
        connection.commit()   # rows are saved together, or not at all
        cursor.execute("SELECT SUM(item_revenue), COUNT(DISTINCT order_id) FROM v_sales")
        revenue, n_orders = cursor.fetchone()
    finally:
        connection.close()
    print(f"\nDone. Revenue: Rs {revenue / 10_000_000:,.2f} crore from {n_orders:,} delivered orders.")


if __name__ == "__main__":
    main()
