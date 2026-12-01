
def test_candidate_can_login(client):
    response = client.post(
        "/auth/login",
        json={
            "email": "candidate@test.example",
            "password": "CandidateTestPassword123!",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["role"] == "candidate"
    assert data["candidate_id"] == 2
    assert data["token_type"] == "bearer"
    assert data["access_token"]


def test_reviewer_can_login(client):
    response = client.post(
        "/auth/login",
        json={
            "email": "reviewer@test.example",
            "password": "ReviewerTestPassword123!",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["role"] == "reviewer"
    assert data["candidate_id"] is None
    assert data["access_token"]


def test_invalid_password_is_rejected(client):
    response = client.post(
        "/auth/login",
        json={
            "email": "candidate@test.example",
            "password": "IncorrectPassword123!",
        },
    )

    assert response.status_code == 401


def test_unknown_email_is_rejected(client):
    response = client.post(
        "/auth/login",
        json={
            "email": "unknown@test.example",
            "password": "SomePassword123!",
        },
    )

    assert response.status_code == 401


def test_auth_me_requires_authentication(client):
    response = client.get("/auth/me")
    assert response.status_code == 401


def test_auth_me_rejects_invalid_token(client):
    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401


def test_candidate_can_access_own_account(client, candidate_headers):
    response = client.get(
        "/auth/me",
        headers=candidate_headers,
    )

    assert response.status_code == 200
    data = response.json()
    assert data["role"] == "candidate"
    assert data["candidate_id"] == 2


def test_reviewer_can_access_own_account(client, reviewer_headers):
    response = client.get(
        "/auth/me",
        headers=reviewer_headers,
    )

    assert response.status_code == 200
    data = response.json()
    assert data["role"] == "reviewer"
    assert data["candidate_id"] is None
