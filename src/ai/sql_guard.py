"""Checks AI-written SQL before it is allowed near the database.

Three layers keep the database safe:
  1. This guard: one read-only SELECT, on known tables only.
  2. A MySQL login that only has SELECT permission.
  3. A 5-second time limit and a row limit when the query runs.
"""
import re

import sqlglot
from sqlglot import exp

ALLOWED_TABLES = {
    "dim_date", "dim_customer", "dim_product",
    "fact_orders", "fact_order_items", "fact_deliveries", "fact_returns", "fact_reviews",
    "v_sales", "v_rfm",
}

# Statement types that change data or settings. getattr skips any a sqlglot version lacks.
_WRITE_NODES = tuple(
    node for node in (getattr(exp, name, None) for name in (
        "Insert", "Update", "Delete", "Merge", "Drop", "Create", "Alter", "TruncateTable",
        "Command", "Into", "Set", "Transaction", "Commit", "Rollback", "Grant", "Revoke",
        "LoadData", "Use", "Lock",
    )) if node is not None
)

_BLOCKED_FUNCTIONS = {"SLEEP", "BENCHMARK", "LOAD_FILE", "GET_LOCK", "RELEASE_LOCK"}

# Text patterns checked on the raw SQL, as a second net under the parser.
_BLOCKED_PATTERNS = [
    (r"/\*!", "MySQL executable comments are not allowed"),
    (r"\bINTO\s+(OUTFILE|DUMPFILE)\b", "writing to files is not allowed"),
    (r"\b(" + "|".join(_BLOCKED_FUNCTIONS) + r")\s*\(", "this function is not allowed"),
]


class UnsafeSQLError(ValueError):
    """The SQL was refused. The message says why, and is sent back to Gemini."""


def validate_sql(sql: str) -> str:
    """Return the SQL if it is a single safe SELECT, otherwise raise UnsafeSQLError."""
    sql = (sql or "").strip().rstrip(";").strip()
    if not sql:
        raise UnsafeSQLError("The query is empty.")

    for pattern, reason in _BLOCKED_PATTERNS:
        if re.search(pattern, sql, flags=re.IGNORECASE):
            raise UnsafeSQLError(f"Refused: {reason}.")

    try:
        statements = [s for s in sqlglot.parse(sql, read="mysql") if s is not None]
    except sqlglot.errors.ParseError as error:
        raise UnsafeSQLError(f"The SQL could not be parsed: {str(error).splitlines()[0]}")

    if len(statements) != 1:
        raise UnsafeSQLError("Only one statement is allowed.")
    root = statements[0]

    set_operation = getattr(exp, "SetOperation", exp.Union)
    if not isinstance(root, (exp.Select, set_operation)):
        raise UnsafeSQLError(f"Only SELECT queries are allowed, not {root.key.upper()}.")

    for node in root.walk():
        if isinstance(node, _WRITE_NODES):
            raise UnsafeSQLError(f"Refused: {node.key.upper()} is not allowed.")
        if isinstance(node, exp.Func):
            name = (node.name if isinstance(node, exp.Anonymous) else node.sql_name()).upper()
            if name in _BLOCKED_FUNCTIONS:
                raise UnsafeSQLError(f"Refused: {name}() is not allowed.")

    cte_names = {cte.alias_or_name.lower() for cte in root.find_all(exp.CTE)}
    for table in root.find_all(exp.Table):
        name = table.name.lower()
        if table.db and table.db.lower() != "bharatbi":
            raise UnsafeSQLError(f"Refused: database '{table.db}' is not allowed.")
        if name not in ALLOWED_TABLES and name not in cte_names:
            raise UnsafeSQLError(f"Unknown table '{table.name}'. Use only: "
                                 f"{', '.join(sorted(ALLOWED_TABLES))}.")
    return sql
