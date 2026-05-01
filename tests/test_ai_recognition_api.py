from app.modules.ai_recognition import service as ai_service


def test_recognition_stores_minimal_history(client, auth_headers, monkeypatch):
    def fake_recognize_with_provider(**kwargs):
        return "Hay una mesa al centro y una silla a la izquierda."

    monkeypatch.setattr(
        ai_service,
        "_recognize_with_provider",
        fake_recognize_with_provider,
    )

    response = client.post(
        "/api/v1/ai/recognize",
        json={
            "mode": "objects",
            "photo_source": "data:image/jpeg;base64,abc123",
            "language_code": "es-CO",
        },
        headers=auth_headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "gemini"
    assert body["model"]
    assert body["fallback"] is False
    assert body["result_text"] == "Hay una mesa al centro y una silla a la izquierda."

    history_response = client.get(
        "/api/v1/ai/history?limit=5",
        headers=auth_headers,
    )

    assert history_response.status_code == 200
    history = history_response.json()
    assert len(history) >= 1
    assert history[0]["mode"] == "objects"
    assert history[0]["provider"] == "gemini"
    assert history[0]["fallback"] is False
    assert history[0]["result_summary"] == body["result_text"]
    assert "photo_source" not in history[0]
    assert "abc123" not in str(history[0])


def test_recognition_history_uses_bounded_limit(client, auth_headers):
    response = client.get(
        "/api/v1/ai/history?limit=100",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_ai_quota_endpoint_returns_usage(client, auth_headers):
    response = client.get(
        "/api/v1/ai/quota",
        headers=auth_headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["max_requests_per_day"] >= 0
    assert body["used_requests_today"] >= 0
    assert body["remaining_requests_today"] >= 0
    assert body["max_gemini_requests_per_day"] >= 0
    assert body["used_gemini_requests_today"] >= 0
    assert body["remaining_gemini_requests_today"] >= 0


def test_ai_recognition_blocks_when_daily_limit_is_reached(
    client,
    auth_headers,
    monkeypatch,
):
    called_provider = False

    def fake_recognize_with_provider(**kwargs):
        nonlocal called_provider
        called_provider = True
        return "No deberia ejecutarse."

    monkeypatch.setattr(
        ai_service,
        "_recognize_with_provider",
        fake_recognize_with_provider,
    )
    monkeypatch.setattr(
        "app.modules.ai_recognition.service.settings.AI_MAX_REQUESTS_PER_USER_PER_DAY",
        0,
    )

    response = client.post(
        "/api/v1/ai/recognize",
        json={
            "mode": "environment",
            "photo_source": "data:image/jpeg;base64,abc123",
            "language_code": "es-CO",
        },
        headers=auth_headers,
    )

    assert response.status_code == 429
    assert called_provider is False


def test_recognition_sends_confirmed_memory_context(
    client,
    auth_headers,
    monkeypatch,
):
    captured_context = {}

    client.post(
        "/api/v1/memory/people",
        json={
            "name": "Aaron Samuel",
            "relationship": "hijo",
            "description": "Nino de la familia confirmado por el usuario.",
        },
        headers=auth_headers,
    )
    client.post(
        "/api/v1/memory/places",
        json={
            "name": "Mi cocina",
            "place_type": "cocina",
            "description": "Lugar de la casa confirmado por el usuario.",
            "city": "Bogota",
        },
        headers=auth_headers,
    )

    def fake_recognize_with_provider(**kwargs):
        captured_context["memory_context"] = kwargs.get("memory_context")
        return "Puede coincidir con una memoria confirmada del usuario."

    monkeypatch.setattr(
        ai_service,
        "_recognize_with_provider",
        fake_recognize_with_provider,
    )

    response = client.post(
        "/api/v1/ai/recognize",
        json={
            "mode": "environment",
            "photo_source": "data:image/jpeg;base64,abc123",
            "language_code": "es-CO",
        },
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert "Aaron Samuel" in captured_context["memory_context"]
    assert "Mi cocina" in captured_context["memory_context"]
    assert "abc123" not in captured_context["memory_context"]
