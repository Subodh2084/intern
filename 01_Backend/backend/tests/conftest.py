import os
from pathlib import Path
from dotenv import load_dotenv
import psycopg2
import pytest
from sqlalchemy.engine import make_url

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

base_db_url = os.getenv(
    "TEST_DATABASE_URL",
    os.getenv("DATABASE_URL", "postgresql+psycopg2://postgres:CHANGE_ME@127.0.0.1:5432/intern_tasks"),
)
parsed_url = make_url(base_db_url)
test_db_name = f"{parsed_url.database}_test"
test_db_url = parsed_url.set(database=test_db_name).render_as_string(hide_password=False)

os.environ["DATABASE_URL"] = test_db_url
os.environ.setdefault("JWT_SECRET", "test-jwt-secret-key-for-automated-suite-32chars")

from fastapi.testclient import TestClient
from app.database import Base, SessionLocal, engine
from app.init_db import init_database
from app.main import app
from app.models import Project, Task, User


def ensure_test_database():
    conn = psycopg2.connect(
        host=parsed_url.host or "127.0.0.1",
        port=parsed_url.port or 5432,
        user=parsed_url.username or "postgres",
        password=parsed_url.password or "",
        dbname="postgres",
    )
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (test_db_name,))
    if not cur.fetchone():
        cur.execute(f'CREATE DATABASE "{test_db_name}"')
    cur.close()
    conn.close()


@pytest.fixture(scope="session", autouse=True)
def setup_postgres_test_db():
    ensure_test_database()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture()
def db_session():
    with SessionLocal() as db:
        db.query(Task).delete()
        db.query(Project).delete()
        db.query(User).delete()
        db.commit()

    init_database(target_engine=engine, session_factory=SessionLocal, include_users=False)
    with TestClient(app) as client:
        yield client, SessionLocal


@pytest.fixture()
def client(db_session):
    test_client, _ = db_session
    return test_client


def register_user(client: TestClient, name: str, email: str, password: str = "ExamStudent!2026"):
    response = client.post(
        "/auth/register",
        json={"name": name, "email": email, "password": password},
    )
    assert response.status_code == 201, response.text
    return response.json()


def auth_headers(token: str):
    return {"Authorization": f"Bearer {token}"}
