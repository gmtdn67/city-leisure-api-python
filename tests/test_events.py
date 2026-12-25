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

@pytest.mark.asyncio
async def test_update_event(client):
    register_response = await client.post(
        "/auth/register",
        json={
            "email": unique_email(),
            "password": "StrongPass123",
        },
    )

    assert register_response.status_code == 201

    auth_data = register_response.json()

    headers = {
        "Authorization": f"Bearer {auth_data['accessToken']}",
    }

    create_response = await client.post(
        "/events",
        headers=headers,
        json={
            "title": "Original title",
            "description": "Original description",
        },
    )

    assert create_response.status_code == 201

    event_id = create_response.json()["id"]

    update_response = await client.patch(
        f"/events/{event_id}",
        headers=headers,
        json={
            "title": "Updated title",
            "description": "Updated description",
            "price": 150000,
        },
    )

    assert update_response.status_code == 200

    updated_event = update_response.json()

    assert updated_event["id"] == event_id
    assert updated_event["title"] == "Updated title"
    assert updated_event["description"] == "Updated description"
    assert updated_event["price"] == 150000

    assert updated_event["status"] == "draft"

    get_response = await client.get(
        f"/events/{event_id}",
        headers=headers,
    )

    assert get_response.status_code == 200

    saved_event = get_response.json()

    assert saved_event["title"] == "Updated title"
    assert saved_event["description"] == "Updated description"
    assert saved_event["price"] == 150000

@pytest.mark.asyncio
async def test_delete_event(client):

    register_response = await client.post(
        "/auth/register",
        json={
            "email": unique_email(),
            "password": "StrongPass123",
        },
    )

    assert register_response.status_code == 201

    auth_data = register_response.json()

    headers = {
        "Authorization": f"Bearer {auth_data['accessToken']}",
    }

    create_response = await client.post(
        "/events",
        headers=headers,
        json={
            "title": "Event to delete",
            "description": "This event will be deleted",
        },
    )

    assert create_response.status_code == 201

    event_id = create_response.json()["id"]

    # 3. Удаляем мероприятие
    delete_response = await client.delete(
        f"/events/{event_id}",
        headers=headers,
    )

    assert delete_response.status_code == 204

    get_response = await client.get(
        f"/events/{event_id}",
        headers=headers,
    )

    assert get_response.status_code == 404

    my_events_response = await client.get(
        "/events/my",
        headers=headers,
    )

    assert my_events_response.status_code == 200

    my_events = my_events_response.json()

    assert my_events["total"] == 0
    assert my_events["items"] == []