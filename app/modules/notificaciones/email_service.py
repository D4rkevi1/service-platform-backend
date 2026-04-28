import smtplib
import ssl

from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

from app.core.settings import settings


class EmailService:

    def send_email(
        self,
        destinatario: str,
        asunto: str,
        cuerpo_html: str,
        attachments: list[dict] | None = None
    ) -> bool:
        try:
            mensaje = MIMEMultipart()
            mensaje["Subject"] = asunto
            mensaje["From"] = settings.EMAIL_FROM
            mensaje["To"] = destinatario

            # 📧 cuerpo
            mensaje.attach(
                MIMEText(
                    cuerpo_html,
                    "html",
                    "utf-8"
                )
            )

            # 📎 adjuntos
            if attachments:
                for file in attachments:
                    part = MIMEBase("application", "octet-stream")
                    part.set_payload(file["content"])

                    encoders.encode_base64(part)

                    part.add_header(
                        "Content-Disposition",
                        f'attachment; filename="{file["filename"]}"'
                    )

                    mensaje.attach(part)

            context = ssl.create_default_context()

            with smtplib.SMTP(
                settings.EMAIL_SERVER,
                settings.EMAIL_PORT
            ) as server:

                server.ehlo()
                server.starttls(context=context)
                server.ehlo()

                server.login(
                    settings.EMAIL_USERNAME,
                    settings.EMAIL_PASSWORD
                )

                server.sendmail(
                    settings.EMAIL_FROM,
                    destinatario,
                    mensaje.as_string()
                )

            return True

        except Exception as e:
            raise Exception(
                f"Error enviando correo: {str(e)}"
            )

    def enviar_correo(
        self,
        destinatario: str,
        asunto: str,
        cuerpo_html: str,
        attachments: list[dict] | None = None
    ) -> bool:
        return self.send_email(destinatario, asunto, cuerpo_html, attachments)


email_service = EmailService()
