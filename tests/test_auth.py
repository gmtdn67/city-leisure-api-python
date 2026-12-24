import uuid

import pytest


def unique_email():
    return f"user_{uuid.uuid4().hex[:12]}@example.com"


@pytest.mark.asyncio
async def test_register(client):
    email = unique_email()

    response = await client.post(
        "/auth/register",
        json={
            "email": email,
            "password": "StrongPass123",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["user"]["email"] == email
    assert data["user"]["role"] == "organizer"
    assert data["accessToken"]
    assert data["refreshToken"]
    assert data["tokenType"] == "bearer"

    assert "passwdHash" not in data["user"]


@pytest.mark.asyncio
async def test_register_duplicate_email(client):
    email = unique_email()

    payload = {
        "email": email,
        "password": "StrongPass123",
    }

    first_response = await client.post("/auth/register", json=payload)
    second_response = await client.post("/auth/register", json=payload)

    assert first_response.status_code == 201
    assert second_response.status_code == 409


@pytest.mark.asyncio
async def test_login_success(client):
    email = unique_email()
    password = "StrongPass123"

    await client.post(
        "/auth/register",
        json={"email": email, "password": password},
    )

    response = await client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["user"]["email"] == email
    assert data["accessToken"]
    assert data["refreshToken"]


@pytest.mark.asyncio
async def test_login_wrong_password(client):
    email = unique_email()

    await client.post(
        "/auth/register",
        json={
            "email": email,
            "password": "StrongPass123",
        },
    )

    response = await client.post(
        "/auth/login",
        json={
            "email": email,
            "password": "WrongPassword123",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


@pytest.mark.asyncio
async def test_get_me(client):
    email = unique_email()

    register_response = await client.post(
        "/auth/register",
        json={
            "email": email,
            "password": "StrongPass123",
        },
    )

    access_token = register_response.json()["accessToken"]

    response = await client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 200
    assert response.json()["email"] == email
    assert response.json()["role"] == "organizer"


@pytest.mark.asyncio
async def test_get_me_without_token(client):
    response = await client.get("/auth/me")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_token(client):
    email = unique_email()

    register_response = await client.post(
        "/auth/register",
        json={
            "email": email,
            "password": "StrongPass123",
        },
    )

    old_refresh_token = register_response.json()["refreshToken"]

    response = await client.post(
        "/auth/refresh",
        json={"refreshToken": old_refresh_token},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["user"]["email"] == email
    assert data["accessToken"]
    assert data["refreshToken"]

    new_refresh_token = data["refreshToken"]

    old_token_response = await client.post(
        "/auth/refresh",
        json={"refreshToken": old_refresh_token},
    )

    assert old_token_response.status_code == 401

    new_token_response = await client.post(
        "/auth/refresh",
        json={"refreshToken": new_refresh_token},
    )

    assert new_token_response.status_code == 200


@pytest.mark.asyncio
async def test_logout(client):
    email = unique_email()

    register_response = await client.post(
        "/auth/register",
        json={
            "email": email,
            "password": "StrongPass123",
        },
    )

    data = register_response.json()

    access_token = data["accessToken"]
    refresh_token = data["refreshToken"]

    response = await client.post(
        "/auth/logout",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Successfully logged out"

    refresh_response = await client.post(
        "/auth/refresh",
        json={"refreshToken": refresh_token},
    )

    assert refresh_response.status_code == 401