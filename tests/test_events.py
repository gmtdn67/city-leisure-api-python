import pytest
from uuid import uuid4


def unique_email():
    return f"user_{uuid4().hex[:8]}@example.com"


@pytest.mark.asyncio
async def test_create_event(client):
    # 1. Регистрируем организатора
    register_response = await client.post(
        "/auth/register",
        json={
            "email": unique_email(),
            "password": "StrongPass123",
        },
    )

    assert register_response.status_code == 201

    auth_data = register_response.json()
    access_token = auth_data["accessToken"]

    headers = {
        "Authorization": f"Bearer {access_token}",
    }

    event_response = await client.post(
        "/events",
        headers=headers,
        json={
            "title": "Python Testing Conference",
            "description": "A conference about Python testing",
        },
    )

    assert event_response.status_code == 201

    event_data = event_response.json()

    assert event_data["title"] == "Python Testing Conference"
    assert event_data["description"] == "A conference about Python testing"
    assert event_data["status"] == "draft"

    assert event_data["ownerId"] == auth_data["user"]["id"]
    assert event_data["id"] is not None

    assert event_data["venue"] is None
    assert event_data["categories"] == []

    my_events_response = await client.get(
        "/events/my",
        headers=headers,
    )

    assert my_events_response.status_code == 200

    my_events = my_events_response.json()

    assert my_events["total"] == 1
    assert len(my_events["items"]) == 1
    assert my_events["items"][0]["id"] == event_data["id"]