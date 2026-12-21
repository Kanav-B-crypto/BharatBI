"""Natural language -> SQL -> answer.

    question -> the LLM writes SQL -> guard checks it -> MySQL (read-only) runs it
             -> if it fails, the error goes back to the LLM, at most 2 more times
             -> the LLM explains the result using only the returned numbers

The LLM is Groq or Gemini, chosen with LLM_PROVIDER in .env (see src/ai/llm.py).
"""
import re
import time
from dataclasses import dataclass, field
from decimal import Decimal

import pandas as pd

from src.ai.schema import SQL_RULES, build_schema_text
from src.ai.sql_guard import UnsafeSQLError, validate_sql
from src.database import get_engine

MAX_ROWS = 500
TIMEOUT_MS = 5000
MAX_RETRIES = 2

EXPLAIN_RULES = """
You explain query results to a business manager in 2 or 3 short sentences.
- Use ONLY numbers that appear in the result. Never invent or estimate numbers.
- Write large rupee amounts in lakh or crore (1 crore = 10,000,000), rounded to 2 decimals, e.g. Rs 99.43 crore.
- Describe relationships as associations, never as causes.
- If the result is empty, say that no matching data was found.
"""


@dataclass
class Answer:
    question: str
    sql: str = ""
    data: pd.DataFrame = None
    explanation: str = ""
    error: str = ""
    attempts: list = field(default_factory=list)   # (sql, error or "ok") for every try
    truncated: bool = False
    seconds: float = 0.0

    @property
    def ok(self):
        return self.data is not None and not self.error

    @property
    def first_try_valid(self):
        return bool(self.attempts) and self.attempts[0][1] == "ok"


def extract_sql(text: str) -> str:
    """Take the SQL out of the LLM's reply, with or without a ```sql block."""
    match = re.search(r"```(?:sql)?\s*(.*?)```", text or "", flags=re.DOTALL | re.IGNORECASE)
    return (match.group(1) if match else text or "").strip()


class Assistant:
    def __init__(self, llm=None):
        if llm is None:
            from src.ai.llm import make_llm
            llm = make_llm()
        self.llm = llm
        self.engine = get_engine(read_only=True)
        connection = self.engine.raw_connection()
        try:
            self.schema = build_schema_text(connection)
        finally:
            connection.close()
        self.system_prompt = self.schema + SQL_RULES

    def run_query(self, sql: str):
        """Run validated SQL with a time limit, returning at most MAX_ROWS rows."""
        connection = self.engine.raw_connection()
        try:
            cursor = connection.cursor()
            cursor.execute(f"SET SESSION MAX_EXECUTION_TIME = {TIMEOUT_MS}")
            cursor.execute(sql)   # no parameters, so % signs in DATE_FORMAT are safe
            columns = [c[0] for c in cursor.description]
            rows = cursor.fetchmany(MAX_ROWS + 1)
        finally:
            connection.close()
        truncated = len(rows) > MAX_ROWS
        rows = [[float(v) if isinstance(v, Decimal) else v for v in row] for row in rows[:MAX_ROWS]]
        return pd.DataFrame(rows, columns=columns), truncated

    def generate_sql(self, question: str, answer: Answer) -> Answer:
        """Write, check and run SQL, fixing it from the error message if needed."""
        prompt = f"Question: {question}"
        for _ in range(1 + MAX_RETRIES):
            sql = extract_sql(self.llm.generate(self.system_prompt, prompt))
            try:
                sql = validate_sql(sql)            # nothing runs unless it passes this
                data, truncated = self.run_query(sql)
            except UnsafeSQLError as error:
                problem = str(error)
            except Exception as error:             # MySQL error: bad column, timeout, ...
                problem = f"MySQL error: {getattr(error, 'args', [error])[-1]}"
            else:
                answer.attempts.append((sql, "ok"))
                answer.sql, answer.data, answer.truncated, answer.error = sql, data, truncated, ""
                return answer
            answer.attempts.append((sql, problem))
            answer.sql, answer.error = sql, problem
            prompt = (f"Question: {question}\n\nYour previous SQL:\n```sql\n{sql}\n```\n"
                      f"It failed with: {problem}\nWrite a corrected query.")
        return answer

    def explain(self, answer: Answer) -> str:
        preview = answer.data.head(20).to_csv(index=False)
        prompt = (f"Question: {answer.question}\nSQL used:\n{answer.sql}\n\n"
                  f"Result ({len(answer.data)} rows, first 20 shown):\n{preview}")
        return self.llm.generate(EXPLAIN_RULES, prompt).strip()

    def ask(self, question: str, explain: bool = True) -> Answer:
        start = time.perf_counter()
        answer = self.generate_sql(question, Answer(question=question))
        answer.seconds = time.perf_counter() - start
        if answer.ok and explain:
            try:
                answer.explanation = self.explain(answer)
            except Exception as error:
                answer.explanation = f"(Could not generate an explanation: {error})"
        return answer
