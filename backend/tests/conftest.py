import os
import sys
import tempfile
from pathlib import Path

import pytest

_tmp = tempfile.mkdtemp(prefix="prepitd_test_")
os.environ["PREPITD_DATA_DIR"] = _tmp
os.environ["PREPITD_DATABASE_URL"] = f"sqlite:///{Path(_tmp, 'test.db').as_posix()}"
os.environ["PREPITD_DEMO"] = "1"  # the API tests use the demo class and the "student" account
os.environ["PREPITD_SECRET_KEY"] = "test-secret-key-for-unit-tests-only-0123456789"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


def _login(client, username, password):
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="session")
def teacher(client):
    return _login(client, "teacher", "teacher123")


@pytest.fixture(scope="session")
def admin(client):
    return _login(client, "admin", "admin123")


@pytest.fixture()
def new_student(client):
    """A brand-new student account (fresh progress) per test."""
    import uuid
    name = "s" + uuid.uuid4().hex[:8]
    r = client.post("/api/auth/register", json={"username": name, "full_name": "Test Student", "password": "secret123"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
