from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine

from app.config import Settings, get_settings
from app.db import get_session
from app.main import create_app


@pytest.fixture()
def test_engine(tmp_path: Path):
    db_file = tmp_path / "test_glosazero.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        echo=False,
        connect_args={"check_same_thread": False},
    )
    from app.models import entities  # noqa: F401

    SQLModel.metadata.create_all(engine)
    return engine


@pytest.fixture()
def db_session(test_engine) -> Generator[Session, None, None]:
    with Session(test_engine) as session:
        yield session


@pytest.fixture()
def client(test_engine, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    monkeypatch.setenv("AUTO_SEED_ON_STARTUP", "false")
    get_settings.cache_clear()
    settings = Settings(AUTO_SEED_ON_STARTUP=False)
    assert not settings.AUTO_SEED_ON_STARTUP

    application = create_app()

    def _override_session() -> Generator[Session, None, None]:
        with Session(test_engine) as session:
            yield session

    application.dependency_overrides[get_session] = _override_session

    with TestClient(application) as test_client:
        yield test_client

    application.dependency_overrides.clear()
    get_settings.cache_clear()
