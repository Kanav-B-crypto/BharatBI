"""One place that knows how to connect to MySQL."""
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def get_engine(with_database=True, read_only=False):
    """Admin login loads data. The read-only login is used by the AI assistant."""
    load_dotenv(PROJECT_ROOT / ".env")
    prefix = "DB_READ_" if read_only else "DB_"
    user = os.getenv(prefix + "USER", "root")
    password = os.getenv(prefix + "PASSWORD")
    if not password or password.startswith("put-your"):
        raise SystemExit(f"Open the .env file and fill in {prefix}PASSWORD.")
    connect_args = {}
    if os.getenv("DB_SSL", "").lower() in ("1", "true", "yes"):
        # Hosted databases such as TiDB Cloud accept only encrypted connections
        import certifi
        connect_args = {"ssl_ca": certifi.where(),
                        "ssl_verify_cert": True,
                        "ssl_verify_identity": True}
    return create_engine(URL.create(
        "mysql+pymysql",
        username=user,
        password=password,
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME", "bharatbi") if with_database else None,
    ), connect_args=connect_args,
       pool_pre_ping=True,    # cloud databases close idle connections: test before use
       pool_recycle=300)
