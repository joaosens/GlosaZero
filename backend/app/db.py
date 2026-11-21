from __future__ import annotations

from collections.abc import Generator
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

from app.config import get_settings

_engines: dict[str, Engine] = {}


def _normalize_database_url(raw_url: str) -> str:
    url = raw_url.strip()
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


def get_engine(database_url: str | None = None) -> Engine:
    url = _normalize_database_url(database_url or get_settings().DATABASE_URL)
    if url not in _engines:
        if url.startswith("sqlite"):
            _engines[url] = create_engine(
                url,
                echo=False,
                connect_args={"check_same_thread": False},
            )
        else:
            _engines[url] = create_engine(
                url,
                echo=False,
                pool_pre_ping=True,
            )
    return _engines[url]


def create_db_and_tables(engine: Engine | None = None) -> None:
    target_engine = engine or get_engine()
    # Import entities so SQLModel metadata registers every table before create_all.
    from app.models import entities  # noqa: F401

    SQLModel.metadata.create_all(target_engine)


def get_session() -> Generator[Session, None, None]:
    with Session(get_engine()) as session:
        yield session
