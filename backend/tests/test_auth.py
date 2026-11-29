from tests.conftest import auth_headers, register


def test_register_login_me(client):
    created = register(client, "Mixed@Example.com")
    assert created["user"]["email"] == "mixed@example.com"
    assert created["user"]["desired_retention"] == 0.9

    login = client.post(
        "/auth/login", json={"email": "mixed@example.com", "password": "password123"}
    )
    assert login.status_code == 200
    me = client.get("/me", headers=auth_headers(login.json()["token"]))
    assert me.status_code == 200
    assert me.json()["email"] == "mixed@example.com"


def test_duplicate_email_conflicts(client):
    register(client)
    response = client.post(
        "/auth/register", json={"email": "a@example.com", "password": "password123"}
    )
    assert response.status_code == 409


def test_wrong_password_and_unknown_email_are_401(client):
    register(client)
    bad = {"email": "a@example.com", "password": "wrong-password"}
    assert client.post("/auth/login", json=bad).status_code == 401
    unknown = {"email": "nobody@example.com", "password": "password123"}
    assert client.post("/auth/login", json=unknown).status_code == 401


def test_requests_without_valid_token_are_401(client):
    assert client.get("/me").status_code == 401
    assert client.get("/me", headers=auth_headers("garbage")).status_code == 401


def test_logout_revokes_token(client, user_headers):
    assert client.post("/auth/logout", headers=user_headers).status_code == 204
    assert client.get("/me", headers=user_headers).status_code == 401


def test_desired_retention_update_and_validation(client, user_headers):
    response = client.patch("/me", json={"desired_retention": 0.95}, headers=user_headers)
    assert response.status_code == 200
    assert response.json()["desired_retention"] == 0.95
    assert (
        client.patch("/me", json={"desired_retention": 1.2}, headers=user_headers).status_code
        == 422
    )
    assert (
        client.patch("/me", json={"desired_retention": 0.5}, headers=user_headers).status_code
        == 422
    )
