import pytest
from app.main import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app({"TESTING": True, "NOTES_DB_PATH": str(tmp_path / "test.db")})
    with app.test_client() as client:
        yield client


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok"}


def test_security_headers(client):
    resp = client.get("/health")
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'none'" in resp.headers["Content-Security-Policy"]


def test_create_and_list_note(client):
    resp = client.post("/notes", json={"title": "First", "content": "Hello DevSecOps"})
    assert resp.status_code == 201

    resp = client.get("/notes")
    assert resp.status_code == 200
    notes = resp.get_json()
    assert len(notes) == 1
    assert notes[0]["title"] == "First"


def test_sqli_payload_is_neutralized(client):
    client.post("/notes", json={"title": "Secret", "content": "Sensitive"})
    resp = client.get("/notes?q=' OR '1'='1")
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_validation_rejects_empty_note(client):
    resp = client.post("/notes", json={"title": "", "content": ""})
    assert resp.status_code == 400
