from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture
def client():
    test_activities = {
        "Chess Club": {
            "description": "Chess",
            "schedule": "Fridays",
            "max_participants": 2,
            "participants": ["existing@example.com"],
        }
    }
    with patch.dict(activities, test_activities, clear=True):
        with TestClient(app) as test_client:
            yield test_client


def test_registration_adds_participant(client):
    # Arrange
    email = "new@example.com"

    # Act
    response = client.post("/activities/Chess%20Club/signup", params={"email": email})

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {email} for Chess Club"}
    participants = client.get("/activities").json()["Chess Club"]["participants"]
    assert participants == ["existing@example.com", email]


def test_duplicate_registration_is_rejected(client):
    # Arrange
    email = "new@example.com"
    first_response = client.post("/activities/Chess%20Club/signup", params={"email": email})
    assert first_response.status_code == 200

    # Act
    response = client.post("/activities/Chess%20Club/signup", params={"email": email})

    # Assert
    assert response.status_code == 400
    assert response.json() == {"detail": "Student already signed up for this activity"}
    participants = client.get("/activities").json()["Chess Club"]["participants"]
    assert participants == ["existing@example.com", email]


def test_registration_for_unknown_activity_is_rejected(client):
    # Arrange
    before = client.get("/activities").json()

    # Act
    response = client.post(
        "/activities/Unknown%20Club/signup", params={"email": "new@example.com"}
    )

    # Assert
    assert response.status_code == 404
    assert response.json() == {"detail": "Activity not found"}
    assert client.get("/activities").json() == before


def test_registration_for_full_activity_is_rejected(client):
    # Arrange
    first_response = client.post(
        "/activities/Chess%20Club/signup", params={"email": "new@example.com"}
    )
    assert first_response.status_code == 200

    # Act
    response = client.post(
        "/activities/Chess%20Club/signup", params={"email": "another@example.com"}
    )

    # Assert
    assert response.status_code == 400
    assert response.json() == {"detail": "Activity is full"}
    participants = client.get("/activities").json()["Chess Club"]["participants"]
    assert participants == ["existing@example.com", "new@example.com"]
