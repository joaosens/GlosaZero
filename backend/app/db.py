from __future__ import annotations

from collections.abc import Generator
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

from app.config import get_settings

_engines: dict[str, Engine] = {}


def get_engine(database_url: str | None = None) -> Engine:
    url = database_url or get_settings().DATABASE_URL
    if url not in _engines:
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        _engines[url] = create_engine(url, echo=False, connect_args=connect_args)
    return _engines[url]


def create_db_and_tables(engine: Engine | None = None) -> None:
    target_engine = engine or get_engine()
    # Import entities so SQLModel metadata registers every table before create_all.
    from app.models import entities  # noqa: F401

    SQLModel.metadata.create_all(target_engine)


def get_session() -> Generator[Session, None, None]:
    with Session(get_engine()) as session:
        yield session
