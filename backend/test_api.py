from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from database import connection
from main import app


@pytest.fixture
def client(db):
    app.dependency_overrides[connection] = lambda: db
    try:
        with TestClient(app) as test:
            yield test
    finally:
        app.dependency_overrides.clear()


def login(client, alias):
    response = client.post("/api/login", json={"email": alias + ".test", "password": "DemoOnly!26"})
    assert response.status_code == 200
    assert set(response.json()) == {"name", "org", "role"}


def test_auth(client):
    assert client.get("/api/checkins").status_code == 401
    client.cookies.set("session", "invalid")
    assert client.get("/api/dashboard").status_code == 401
    client.cookies.clear()
    assert client.post("/api/login", json={"email":"alex@acme.test", "password":"wrong"}).status_code == 401
    login(client, "alex@acme")
    assert client.get("/api/dashboard?role=hr").status_code == 403
    assert client.post("/api/logout").is_success
    assert client.get("/api/me").status_code == 401


def test_roles_and_organizations(client):
    login(client, "hr@acme")
    assert client.get("/api/checkins").status_code == 403
    assert client.post("/api/checkins", json=dict(id=str(uuid4()), answers=[1]*3, submit=True)).status_code == 403
    report = client.get("/api/dashboard?organization_id=2").json()
    assert report["summary"]["eligible"] == 23
    assert set(report) == {"teams","summary","breakdown"}
    assert set(report["summary"]) == {"eligible","respondents","average","participation"}
    for row in report["breakdown"]:
        assert set(row) == {"team","eligible","respondents","participation"}
    assert "average" not in client.get("/api/dashboard?team=Marketing").json()["summary"]
    assert client.get("/api/dashboard?team=Product").status_code == 404
    login(client, "hr@beta")
    assert client.get("/api/dashboard?team=Engineering").status_code == 404
    assert client.get("/api/dashboard").json()["summary"]["eligible"] == 18


def test_employee(client):
    login(client, "alex@acme")
    draft = dict(id=str(uuid4()), answers=[0, None, 3], submit=False)
    for key in ("organization_id", "employee_id", "user_id", "role", "score"):
        assert client.post("/api/checkins", json={**draft, key: 1}).status_code == 422
    assert client.post("/api/checkins", json=draft).is_success
    login(client, "engineering8@acme")
    assert client.get("/api/checkins?employee_id=1").json()["draft"] is None
    assert client.post("/api/checkins", json=draft).status_code == 409
    login(client, "alex@acme")
    assert client.get("/api/checkins").json()["draft"]["answers"] == draft["answers"]
    for n in [None, True, -1, 11, "2"]:
        assert client.post("/api/checkins", json=dict(draft, submit=True, answers=[0,n,3])).status_code == 422
    body = dict(draft, submit=True, answers=[0,10,3])
    assert client.post("/api/checkins", json=body).json()["latest"]["score"] == 43.3
    assert client.post("/api/checkins", json=body).status_code == 409
    assert client.post("/api/checkins", json=draft).status_code == 409
