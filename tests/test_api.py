from fastapi.testclient import TestClient
from app.main import app


def test_faq_query():
    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={"message": "What is your return policy?"}
        )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "completed"
    assert data["category"] == "faq"
    assert data["response"]


def test_ticket_approval():
    with TestClient(app) as client:
        # Submit an order issue
        chat_response = client.post(
            "/chat",
            json={"message": "My order has not arrived in five days."}
        )

        assert chat_response.status_code == 200

        chat_data = chat_response.json()
        assert chat_data["status"] == "approval_required"

        thread_id = chat_data["thread_id"]

        # Approve ticket creation
        approval_response = client.post(
            f"/approval/{thread_id}",
            json={"approved": True}
        )

    assert approval_response.status_code == 200

    data = approval_response.json()

    assert data["approved"] is True
    assert data["ticket_id"] is not None


def test_ticket_rejection():
    with TestClient(app) as client:
        # Submit an order issue
        chat_response = client.post(
            "/chat",
            json={"message": "My order has not arrived in five days."}
        )

        chat_data = chat_response.json()
        assert chat_data["status"] == "approval_required"

        thread_id = chat_data["thread_id"]

        # Reject ticket creation
        approval_response = client.post(
            f"/approval/{thread_id}",
            json={"approved": False}
        )

    assert approval_response.status_code == 200

    data = approval_response.json()

    assert data["approved"] is False
    assert data["ticket_id"] is None


def test_invalid_approval():
    with TestClient(app) as client:
        response = client.post(
            "/approval/non-existent-thread",
            json={"approved": True}
        )

    assert response.status_code == 404


def test_invalid_message():
    with TestClient(app) as client:
        # Whitespace-only message
        empty_response = client.post(
            "/chat",
            json={"message": "   "}
        )

        # Message exceeding 2000 characters
        long_response = client.post(
            "/chat",
            json={"message": "a" * 2001}
        )

    assert empty_response.status_code == 422
    assert long_response.status_code == 422