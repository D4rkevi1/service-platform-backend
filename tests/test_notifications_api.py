from app.modules.auditoria.model import Auditoria


def test_send_email_requires_authentication(client):
    response = client.post(
        "/api/v1/notifications/send-email",
        data={
            "recipients": "one@example.com",
            "subject": "Test",
            "html_body": "<p>Hello</p>",
        },
    )

    assert response.status_code == 401


def test_send_email_sends_to_all_recipients_and_audits(
    client,
    admin_headers,
    db_session,
    monkeypatch,
):
    sent_messages = []

    def fake_send_email(email, subject, html_body, attachments):
        sent_messages.append(
            {
                "email": email,
                "subject": subject,
                "html_body": html_body,
                "attachments": attachments,
            }
        )
        return True

    monkeypatch.setattr(
        "app.modules.notificaciones.service.email_service.send_email",
        fake_send_email,
    )

    response = client.post(
        "/api/v1/notifications/send-email",
        data={
            "recipients": ["one@example.com", "two@example.com"],
            "subject": "Welcome",
            "html_body": "<p>Hello</p>",
        },
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json() == {"message": "Emails sent successfully"}
    assert sent_messages == [
        {
            "email": "one@example.com",
            "subject": "Welcome",
            "html_body": "<p>Hello</p>",
            "attachments": [],
        },
        {
            "email": "two@example.com",
            "subject": "Welcome",
            "html_body": "<p>Hello</p>",
            "attachments": [],
        },
    ]

    audit = (
        db_session.query(Auditoria)
        .filter(
            Auditoria.modulo == "notifications",
            Auditoria.accion == "SEND_EMAIL",
        )
        .first()
    )
    assert audit is not None
    assert "one@example.com" in audit.detalle
    assert audit.request_id


def test_send_email_rejects_large_attachments(client, admin_headers):
    response = client.post(
        "/api/v1/notifications/send-email",
        data={
            "recipients": "one@example.com",
            "subject": "Test",
            "html_body": "<p>Hello</p>",
        },
        files={
            "files": (
                "large.txt",
                b"x" * (5 * 1024 * 1024 + 1),
                "text/plain",
            )
        },
        headers=admin_headers,
    )

    assert response.status_code == 400
    assert response.json()["message"] == "File large.txt exceeds the allowed size"


def test_send_email_requires_recipients(client, admin_headers):
    response = client.post(
        "/api/v1/notifications/send-email",
        data={
            "subject": "Test",
            "html_body": "<p>Hello</p>",
        },
        headers=admin_headers,
    )

    assert response.status_code == 422
