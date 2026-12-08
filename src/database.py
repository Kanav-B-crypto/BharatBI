"""One place that knows how to connect to MySQL."""
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def get_engine(with_database=True):
    load_dotenv(PROJECT_ROOT / ".env")
    password = os.getenv("DB_PASSWORD")
    if not password or password == "put-your-mysql-password-here":
        raise SystemExit("Open the .env file and put your MySQL password in DB_PASSWORD.")
    return create_engine(URL.create(
        "mysql+pymysql",
        username=os.getenv("DB_USER", "root"),
        password=password,
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME", "bharatbi") if with_database else None,
    ))
