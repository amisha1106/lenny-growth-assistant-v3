from fastapi.testclient import TestClient
import app.main as main


def test_root():
    client = TestClient(main.app)
    response = client.get("/")
    assert response.status_code == 200
    assert "Lenny Growth Assistant" in response.text


def test_health_contract(monkeypatch):
    monkeypatch.setattr(main, "SessionLocal", lambda: None)
    # Contract check without requiring a running database.
    response = TestClient(main.app).get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert set(["status", "database", "provider"]).issubset(payload)


def test_sanitize_html():
    from app.artifacts import sanitize_html
    dirty = '<div onclick="alert(1)"><script>alert(1)</script><a href="javascript:alert(1)">x</a></div>'
    clean = sanitize_html(dirty)
    assert "<script" not in clean.lower()
    assert "onclick" not in clean.lower()
    assert "javascript:" not in clean.lower()


def test_chat_requires_existing_session(monkeypatch):
    class FakeDB:
        def get(self, *_args):
            return None
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass

    monkeypatch.setattr(main, "SessionLocal", lambda: FakeDB())
    response = TestClient(main.app).post("/api/chat", json={"session_id": "a" * 32, "message": "What is product-market fit?"})
    assert response.status_code == 404
