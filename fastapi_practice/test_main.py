from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_summarize():
    response = client.post(
        "/ai/summarize",
        json={
            "text": "FastAPI is a Python framework."
        }
    )

    assert response.status_code == 200
    assert response.json()["summary"] == "This is a sample summary of your text."


def test_ask():
    response = client.post(
        "/ai/ask",
        json={
            "question": "What is FastAPI?"
        }
    )

    assert response.status_code == 200
    assert len(response.json()["sources"]) > 0

def test_empty_summarize():
    response = client.post(
        "/ai/summarize",
        json={
            "text": "   "
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Text cannot be empty"

def test_protected_without_token():
    response = client.get("/protected")

    assert response.status_code == 401

def test_create_student():
    response = client.post(
        "/students",
        json={
            "name": "Pytest Student",
            "age": 20,
            "email": "pytest@example.com",
            "phone": "03001234567"
        }
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Pytest Student"
def test_student_not_found():
    response = client.get("/students/999999")

    assert response.status_code == 404

def test_invalid_ai_response(monkeypatch):
    async def fake_ai_provider(text: str):
        return {"wrong_field": "bad output"}

    monkeypatch.setattr("main.mock_ai_provider", fake_ai_provider)

    response = client.post(
        "/ai/summarize",
        json={"text": "Some text"}
    )

    assert response.status_code == 502