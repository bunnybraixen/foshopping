import os

# Set before importing the app: tests must never touch the real database.
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://foshopping:foshopping@localhost:5433/foshopping_test",
)

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import Base, engine
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def migrated_database():
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(autouse=True)
def clean_tables():
    tables = ", ".join(t.name for t in Base.metadata.sorted_tables if t.name != "categories")
    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))


@pytest.fixture
def db():
    with Session(engine) as session:
        yield session


@pytest.fixture
def new_device():
    """Each call is a different phone, with its own cookies."""
    return lambda: TestClient(app)


@pytest.fixture
def anon(new_device):
    return new_device()


FAMILY = {
    "members": [
        {"name": "Ana", "color": "rose"},
        {"name": "Beto", "color": "blue"},
        {"name": "Carla", "color": "green"},
    ],
    "admin_index": 0,
    "admin_password": "clave-ana",
}


@pytest.fixture
def admin(new_device):
    """Ana's phone, right after finishing the setup wizard. Ids: Ana 1, Beto 2, Carla 3."""
    client = new_device()
    assert client.post("/api/setup", json=FAMILY).status_code == 201
    return client


@pytest.fixture
def beto(admin, new_device):
    client = new_device()
    response = client.post("/api/auth/claim", json={"member_id": 2, "password": "clave-beto"})
    assert response.status_code == 200
    return client
