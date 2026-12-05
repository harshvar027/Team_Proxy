"""
Baari — app/database.py
SQLAlchemy engine, session factory, and startup hook.
Uses WAL mode and enforces foreign keys for SQLite.
"""

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.config import settings


_db_url = settings.database_url

# Normalize PostgreSQL URLs for SQLAlchemy 2.x:
# Railway gives postgres:// or postgresql:// — rewrite to use psycopg2 explicitly
if _db_url.startswith("postgres://"):
    _db_url = _db_url.replace("postgres://", "postgresql+psycopg2://", 1)
elif _db_url.startswith("postgresql://") and "+psycopg" not in _db_url:
    _db_url = _db_url.replace("postgresql://", "postgresql+psycopg2://", 1)

# For SQLite we need check_same_thread=False so FastAPI's thread pool works.
connect_args = {}
if _db_url.startswith("sqlite"):
    connect_args["check_same_thread"] = False

engine = create_engine(
    _db_url,
    connect_args=connect_args,
    echo=False,
    pool_pre_ping=True,
    pool_reset_on_return="rollback",
)


# Enable WAL mode and foreign keys on every new SQLite connection only.
@event.listens_for(engine, "connect")
def _set_sqlite_pragmas(dbapi_conn, _connection_record):
    """Set WAL journal mode and enforce foreign keys for SQLite only."""
    if not _db_url.startswith("sqlite"):
        return
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL;")
    cursor.execute("PRAGMA foreign_keys=ON;")
    cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""
    pass
