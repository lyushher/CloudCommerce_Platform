from collections.abc import Generator
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app

from uuid import UUID
from app.models.user import User

TEST_DATABASE_URL = "sqlite+pysqlite:///:memory:"

engine = create_engine(TEST_DATABASE_URL, 
                       connect_args={"check_same_thread":False,
                                     "autocommit": False},
                                       poolclass= StaticPool)

TestingSessionLocal = sessionmaker(autoflush=False, expire_on_commit=False)

@pytest.fixture(scope="session", autouse=True)
def create_test_database() -> Generator[None, None, None]:
    Base.metadata.create_all(bind=engine)

    yield

    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    connection = engine.connect()
    transaction = connection.begin()

    db= TestingSessionLocal(bind=connection, join_transaction_mode="create_savepoint")

    try:
        yield db

    finally:
        db.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def authenticated_client(client: TestClient) -> TestClient:
    credentials = {
        "email": "authenticated@example.com",
        "password": "password123",
    }

    registration = client.post(
        "/users",
        json={**credentials, "username": "authenticated"},
    )
    assert registration.status_code == 201

    login = client.post("/auth/login", json=credentials)
    assert login.status_code == 200

    token = login.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client

@pytest.fixture
def admin_client(client: TestClient, db_session: Session) -> Generator[TestClient, None, None]:
    credentials = {
        "email": "admin-test@example.com",
        "password": "password123",
    }

    registration = client.post(
        "/users",
        json={**credentials, "username": "admin_test"},
    )
    assert registration.status_code == 201

    user = db_session.get(User, UUID(registration.json()["user_id"]))
    assert user is not None
    user.role = "admin"
    db_session.commit()

    login = client.post("/auth/login", json=credentials)
    assert login.status_code == 200
    token = login.json()["access_token"]

    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as admin:
        yield admin