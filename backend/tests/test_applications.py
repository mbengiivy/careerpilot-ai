def test_unauthenticated_application_access_is_rejected(client):
    response = client.get("/applications/1")

    assert response.status_code == 401


def test_candidate_can_access_own_application(
    client,
    candidate_headers,
):
    response = client.get(
        "/applications/1",
        headers=candidate_headers,
    )

    assert response.status_code == 200
    assert response.json()["candidate_id"] == 2


def test_candidate_cannot_access_another_application(
    client,
    candidate_headers,
):
    response = client.get(
        "/applications/2",
        headers=candidate_headers,
    )

    assert response.status_code == 403


def test_candidate_can_list_own_applications(
    client,
    candidate_headers,
):
    response = client.get(
        "/applications/candidate/2",
        headers=candidate_headers,
    )

    assert response.status_code == 200

    applications = response.json()

    assert len(applications) == 1
    assert applications[0]["candidate_id"] == 2


def test_candidate_cannot_list_another_candidates_applications(
    client,
    candidate_headers,
):
    response = client.get(
        "/applications/candidate/1",
        headers=candidate_headers,
    )

    assert response.status_code == 403


def test_candidate_can_list_own_documents(
    client,
    candidate_headers,
):
    response = client.get(
        "/applications/1/documents",
        headers=candidate_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["document_type"] == "tailored_cv"


def test_candidate_cannot_list_another_applications_documents(
    client,
    candidate_headers,
):
    response = client.get(
        "/applications/2/documents",
        headers=candidate_headers,
    )

    assert response.status_code == 403


def test_candidate_can_read_own_application_history(
    client,
    candidate_headers,
):
    response = client.get(
        "/applications/1/history",
        headers=candidate_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_candidate_cannot_read_another_applications_history(
    client,
    candidate_headers,
):
    response = client.get(
        "/applications/2/history",
        headers=candidate_headers,
    )

    assert response.status_code == 403


def test_candidate_cannot_download_another_applications_document(
    client,
    candidate_headers,
):
    response = client.get(
        "/applications/2/documents/2/download",
        headers=candidate_headers,
    )

    assert response.status_code == 403



def test_cv_generation_requires_openai_configuration(
    client,
    candidate_headers,
    monkeypatch,
):
    from app.config import settings

    monkeypatch.setattr(settings, "OPENAI_API_KEY", None)

    response = client.post(
        "/applications/1/generate-cv",
        headers=candidate_headers,
    )

    assert response.status_code == 503
    assert "OPENAI_API_KEY" in response.json()["detail"]


def test_candidate_can_reach_approval_for_own_application(
    client,
    candidate_headers,
):
    # The fixture application is still a draft, so authorization succeeds
    # and the endpoint rejects the invalid state with 409.
    response = client.post(
        "/applications/1/approve",
        headers=candidate_headers,
        json={},
    )

    assert response.status_code == 409


def test_candidate_cannot_approve_another_candidates_application(
    client,
    candidate_headers,
):
    response = client.post(
        "/applications/2/approve",
        headers=candidate_headers,
        json={},
    )

    assert response.status_code == 403


def test_candidate_can_reach_rejection_for_own_application(
    client,
    candidate_headers,
):
    response = client.post(
        "/applications/1/reject",
        headers=candidate_headers,
        json={},
    )

    assert response.status_code == 409


def test_candidate_cannot_create_application_from_another_candidates_match(
    client,
    candidate_headers,
):
    response = client.post(
        "/applications/from-match/2",
        headers=candidate_headers,
    )

    assert response.status_code == 403


def test_candidate_can_use_own_match(
    client,
    candidate_headers,
):
    response = client.post(
        "/applications/from-match/1",
        headers=candidate_headers,
    )

    assert response.status_code == 200
    assert response.json()["candidate_id"] == 2


def test_candidate_cannot_submit_draft_application(
    client,
    candidate_headers,
):
    response = client.post(
        "/applications/1/submit",
        headers=candidate_headers,
        json={"submission_reference": "TEST-REFERENCE"},
    )

    assert response.status_code == 409


def test_inactive_reviewer_cannot_access_application(
    client,
    reviewer_headers,
):
    response = client.get(
        "/applications/2",
        headers=reviewer_headers,
    )

    assert response.status_code == 401


def test_inactive_reviewer_cannot_access_application_documents(
    client,
    reviewer_headers,
):
    response = client.get(
        "/applications/2/documents",
        headers=reviewer_headers,
    )

    assert response.status_code == 401


def test_inactive_reviewer_cannot_access_application_history(
    client,
    reviewer_headers,
):
    response = client.get(
        "/applications/2/history",
        headers=reviewer_headers,
    )

    assert response.status_code == 401


def test_inactive_reviewer_cannot_approve_draft_application(
    client,
    reviewer_headers,
):
    response = client.post(
        "/applications/1/approve",
        headers=reviewer_headers,
        json={"approval_note": "Automated test"},
    )

    assert response.status_code == 401


def test_inactive_reviewer_cannot_submit_draft_application(
    client,
    reviewer_headers,
):
    response = client.post(
        "/applications/1/submit",
        headers=reviewer_headers,
        json={"submission_reference": "TEST-REFERENCE"},
    )

    assert response.status_code == 401


def test_single_candidate_account_can_approve_own_pending_application(
    client,
    candidate_headers,
):
    from app.database import SessionLocal
    from app.models.application import Application

    with SessionLocal() as db:
        application = db.get(Application, 1)
        application.status = "pending_approval"
        db.commit()

    response = client.post(
        "/applications/1/approve",
        headers=candidate_headers,
        json={"approval_note": "Reviewed and approved by candidate"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "approved"

    # Restore the fixture state so this test does not affect other cases.
    with SessionLocal() as db:
        application = db.get(Application, 1)
        application.status = "draft"
        application.approved_at = None
        application.approval_note = None
        db.commit()
