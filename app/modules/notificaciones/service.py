from app.modules.notificaciones.email_service import email_service
from app.modules.auditoria import service as audit_service


async def send_email(
    db,
    recipients: list[str],
    subject: str,
    html_body: str,
    files=None,
    ip_address: str | None = None,
    request_id: str | None = None
):
    attachments = []

    # 📎 procesar archivos (si existen)
    if files:
        for file in files:
            content = await file.read()

            attachments.append({
                "filename": file.filename,
                "content": content,
                "content_type": file.content_type
            })

    # 📧 enviar correos
    for email in recipients:
        email_service.send_email(
            email,
            subject,
            html_body,
            attachments
        )

    # 🧾 auditoría
    audit_service.registrar_auditoria(
        db,
        modulo="notifications",
        accion="SEND_EMAIL",
        entidad_id=None,
        usuario_id=None,
        detalle=f"Email sent to {recipients}",
        ip_address=ip_address,
        request_id=request_id
    )

    return {
        "message": "Emails sent successfully"
    }
