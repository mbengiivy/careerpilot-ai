def test_candidate_can_access_own_profile(client, candidate_headers):
    response = client.get(
        "/candidates/2",
        headers=candidate_headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == 2


def test_candidate_cannot_access_another_profile(
    client,
    candidate_headers,
):
    response = client.get(
        "/candidates/1",
        headers=candidate_headers,
    )

    assert response.status_code == 403


def test_candidate_cannot_list_all_profiles(
    client,
    candidate_headers,
):
    response = client.get(
        "/candidates/",
        headers=candidate_headers,
    )

    assert response.status_code == 403


def test_candidate_cannot_create_profile(
    client,
    candidate_headers,
):
    response = client.post(
        "/candidates/",
        headers=candidate_headers,
        json={
            "full_name": "Unauthorized Candidate",
            "location": "Nairobi",
            "headline": "Test",
            "summary": "Should not be created.",
            "target_roles": [],
            "skills": [],
            "certifications": [],
        },
    )

    assert response.status_code == 403


def test_inactive_reviewer_cannot_list_profiles(client, reviewer_headers):
    response = client.get(
        "/candidates/",
        headers=reviewer_headers,
    )

    assert response.status_code == 401


def test_candidate_cannot_run_discovery_for_another_candidate(
    client,
    candidate_headers,
):
    response = client.post(
        "/discovery/run?candidate_id=1",
        headers=candidate_headers,
    )

    assert response.status_code == 403


def test_candidate_discovery_uses_own_profile(
    client,
    candidate_headers,
    monkeypatch,
):
    import app.api.discovery as discovery_module

    captured = {}

    def fake_run_discovery(db, candidate_id):
        captured["candidate_id"] = candidate_id
        return {"candidate_id": candidate_id, "status": "test"}

    monkeypatch.setattr(
        discovery_module,
        "run_discovery",
        fake_run_discovery,
    )

    response = client.post(
        "/discovery/run",
        headers=candidate_headers,
    )

    assert response.status_code == 200
    assert captured["candidate_id"] == 2
    assert response.json()["candidate_id"] == 2


def test_inactive_reviewer_cannot_run_discovery_without_candidate_id(
    client,
    reviewer_headers,
):
    response = client.post(
        "/discovery/run",
        headers=reviewer_headers,
    )

    assert response.status_code == 401


def test_inactive_reviewer_cannot_run_discovery_for_selected_candidate(
    client,
    reviewer_headers,
    monkeypatch,
):
    import app.api.discovery as discovery_module

    def fake_run_discovery(db, candidate_id):
        return {"candidate_id": candidate_id, "status": "test"}

    monkeypatch.setattr(
        discovery_module,
        "run_discovery",
        fake_run_discovery,
    )

    response = client.post(
        "/discovery/run?candidate_id=1",
        headers=reviewer_headers,
    )

    assert response.status_code == 401


def test_automation_token_can_run_discovery_for_configured_candidate(
    client,
    monkeypatch,
):
    import app.api.discovery as discovery_module

    captured = {}

    def fake_run_discovery(db, candidate_id):
        captured["candidate_id"] = candidate_id
        return {"candidate_id": candidate_id, "status": "test"}

    monkeypatch.setattr(discovery_module, "run_discovery", fake_run_discovery)

    response = client.post(
        "/discovery/run?candidate_id=2",
        headers={"X-CareerPilot-Automation-Key": "test-automation-token-" + ("x" * 32)},
    )

    assert response.status_code == 200
    assert captured["candidate_id"] == 2


def test_automation_token_cannot_target_another_candidate(client):
    response = client.post(
        "/discovery/run?candidate_id=1",
        headers={"X-CareerPilot-Automation-Key": "test-automation-token-" + ("x" * 32)},
    )

    assert response.status_code == 403


def test_automation_token_cannot_access_unrelated_routes(client):
    response = client.get(
        "/candidates/2",
        headers={"X-CareerPilot-Automation-Key": "test-automation-token-" + ("x" * 32)},
    )

    assert response.status_code == 401


def test_automation_token_is_required_for_machine_access(client):
    response = client.post("/discovery/run?candidate_id=2")

    assert response.status_code == 401


def test_automation_token_can_recalculate_matches_for_configured_candidate(
    client,
):
    response = client.post(
        "/matches/2",
        headers={"X-CareerPilot-Automation-Key": "test-automation-token-" + ("x" * 32)},
    )

    assert response.status_code == 200


def test_automation_token_cannot_recalculate_another_candidates_matches(
    client,
):
    response = client.post(
        "/matches/1",
        headers={"X-CareerPilot-Automation-Key": "test-automation-token-" + ("x" * 32)},
    )

    assert response.status_code == 403
