from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app

client = TestClient(create_app())


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["storage_backend"] in {"memory", "sqlite"}


def test_get_active_form() -> None:
    response = client.get(
        "/v1/public/forms/active",
        params={"form_type": "post_match", "locale": "es"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["form_id"] == "form_post_match_es"
    assert payload["locale"] == "es"
    assert len(payload["questions"]) >= 2


def test_create_publish_form_and_submit_feedback() -> None:
    create_payload = {
        "form_type": "nps",
        "supported_locales": ["es", "en"],
        "title_i18n": {"es": "NPS Encuesta", "en": "NPS Survey"},
        "description_i18n": {"es": "Ayudanos a mejorar", "en": "Help us improve"},
        "questions": [
            {
                "question_id": "q_nps",
                "type": "rating",
                "required": True,
                "order": 1,
                "label_i18n": {"es": "Que tan probable es que recomiendes?", "en": "How likely are you to recommend?"},
                "validation": {"min_value": 0, "max_value": 10},
            },
            {
                "question_id": "q_comment",
                "type": "text",
                "required": False,
                "order": 2,
                "label_i18n": {"es": "Comentario", "en": "Comment"},
                "validation": {"max_length": 200},
            },
        ],
        "targeting": {"product": "padmi", "country": "MX", "channel": "mobile"},
    }

    create_response = client.post("/v1/backoffice/forms", json=create_payload)
    assert create_response.status_code == 201
    created = create_response.json()

    publish_response = client.post(
        f"/v1/backoffice/forms/{created['form_id']}/versions/{created['version']}/publish"
    )
    assert publish_response.status_code == 200

    active_response = client.get(
        "/v1/public/forms/active",
        params={
            "form_type": "nps",
            "locale": "es",
            "product": "padmi",
            "country": "MX",
            "channel": "mobile",
        },
    )
    assert active_response.status_code == 200
    active_form = active_response.json()

    submission_response = client.post(
        f"/v1/public/forms/{active_form['form_id']}/submissions",
        json={
            "form_version": active_form["version"],
            "locale": "es",
            "channel": "mobile",
            "country": "MX",
            "product_context": "padmi",
            "responses": [
                {"question_id": "q_nps", "type": "rating", "value": 9},
                {"question_id": "q_comment", "type": "text", "value": "Buen producto"},
            ],
            "actor": {"user_id": "user_1", "agent": "app"},
        },
    )
    assert submission_response.status_code == 201
    submission = submission_response.json()
    assert submission["form_id"] == active_form["form_id"]


def test_reject_submission_missing_required_question() -> None:
    response = client.post(
        "/v1/public/forms/form_post_match_es/submissions",
        json={
            "form_version": 1,
            "locale": "es",
            "channel": "mobile",
            "responses": [
                {"question_id": "q_reason", "type": "single_choice", "value": "generic"}
            ],
            "actor": {"user_id": "user_2", "agent": "app"},
        },
    )
    assert response.status_code == 422
    payload = response.json()
    assert payload["error"]["code"] == "VALIDATION_ERROR"


def test_reject_submission_invalid_option() -> None:
    response = client.post(
        "/v1/public/forms/form_post_match_es/submissions",
        json={
            "form_version": 1,
            "locale": "es",
            "channel": "mobile",
            "responses": [
                {"question_id": "q_score", "type": "rating", "value": 4},
                {"question_id": "q_reason", "type": "single_choice", "value": "invalid_option"},
            ],
        },
    )
    assert response.status_code == 422
    payload = response.json()
    assert payload["error"]["code"] == "VALIDATION_ERROR"


def test_sqlite_persistence_between_app_instances(tmp_path: Path) -> None:
    db_path = tmp_path / "feedback.sqlite"

    app_one = create_app(storage_backend="sqlite", sqlite_path=str(db_path))
    client_one = TestClient(app_one)

    create_response = client_one.post(
        "/v1/backoffice/forms",
        json={
            "form_type": "incident",
            "supported_locales": ["es"],
            "title_i18n": {"es": "Formulario Incidente"},
            "questions": [
                {
                    "question_id": "q_incident_score",
                    "type": "rating",
                    "required": True,
                    "order": 1,
                    "label_i18n": {"es": "Que tan grave fue?"},
                    "validation": {"min_value": 1, "max_value": 5},
                }
            ],
        },
    )
    assert create_response.status_code == 201
    created = create_response.json()

    publish_response = client_one.post(
        f"/v1/backoffice/forms/{created['form_id']}/versions/{created['version']}/publish"
    )
    assert publish_response.status_code == 200

    app_two = create_app(storage_backend="sqlite", sqlite_path=str(db_path))
    client_two = TestClient(app_two)

    list_response = client_two.get("/v1/backoffice/forms", params={"form_type": "incident", "status": "active"})
    assert list_response.status_code == 200
    listed = list_response.json()
    assert listed["total"] >= 1

    active_response = client_two.get(
        "/v1/public/forms/active",
        params={"form_type": "incident", "locale": "es"},
    )
    assert active_response.status_code == 200
    assert active_response.json()["form_id"] == created["form_id"]
