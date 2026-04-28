import urllib.parse
from psycopg2 import pool as pg_pool
from langgraph.checkpoint.postgres import PostgresSaver

from backend.config import settings
from backend.core.logging import logger

_pool = None


def get_postgres_pool() -> pg_pool.SimpleConnectionPool:
    """Parse DATABASE_URL and return a psycopg2 connection pool."""
    parsed = urllib.parse.urlparse(settings.DATABASE_URL)
    return pg_pool.SimpleConnectionPool(
        1,
        10,
        user=parsed.username,
        password=parsed.password,
        host=parsed.hostname,
        port=parsed.port,
        database=parsed.path.lstrip("/"),
    )


def get_checkpointer() -> PostgresSaver:
    """Return a LangGraph PostgresSaver backed by a shared connection pool."""
    global _pool
    if _pool is None:
        _pool = get_postgres_pool()
        logger.info("Initialized PostgreSQL connection pool for LangGraph checkpointer")
    checkpointer = PostgresSaver(_pool)
    checkpointer.setup()
    return checkpointer
