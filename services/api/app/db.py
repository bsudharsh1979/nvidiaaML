"""Database engine, session, and base model.

Uses SQLAlchemy 2.0. Defaults to SQLite (file-backed, zero-config) but works unchanged on
PostgreSQL by setting DATABASE_URL. Embeddings are stored as JSON so the same schema runs on
both; on Postgres you may later migrate the column to `pgvector` (see docs/ARCHITECTURE.md).
"""
from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import settings

connect_args = {"check_same_thread": False} if settings.is_sqlite else {}
engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    pool_pre_ping=True,
    future=True,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables. Recreate SQLite if a previous integer-id schema is present."""
    from sqlalchemy import inspect as sa_inspect

    from . import models  # noqa: F401  (register models on Base.metadata)

    if settings.is_sqlite:
        insp = sa_inspect(engine)
        if "source_artifacts" in insp.get_table_names():
            cols = {c["name"]: c for c in insp.get_columns("source_artifacts")}
            id_type = str(cols.get("id", {}).get("type", "")).upper()
            if id_type and "INT" in id_type and "CHAR" not in id_type:
                Base.metadata.drop_all(bind=engine)

    Base.metadata.create_all(bind=engine)
