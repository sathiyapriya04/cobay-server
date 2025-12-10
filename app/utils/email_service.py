import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from typing import Iterable, Optional, Tuple

from app.config import settings


Attachment = Tuple[str, bytes, str]  # (filename, content_bytes, mime_type)


def _print_debug(subject: str, body: str) -> None:
    print("EMAIL debug output:")
    print("Subject:", subject)
    print("Body:", body)


def send_email(
    subject: str,
    body: str,
    to_email: Optional[str] = None,
    html: bool = False,
    attachments: Optional[Iterable[Attachment]] = None,
) -> None:


    to_email = to_email or settings.EMAIL_TO
    if not to_email or not settings.EMAIL_FROM:
        _print_debug(subject, body)
        return

    # If SMTP settings are not provided, just print instead of failing hard.
    smtp_host = getattr(settings, "EMAIL_SMTP_HOST", None) or "smtp.gmail.com"
    smtp_port = int(getattr(settings, "EMAIL_SMTP_PORT", 587))
    smtp_user = getattr(settings, "EMAIL_SMTP_USER", None) or settings.EMAIL_FROM
    smtp_password = getattr(settings, "EMAIL_SMTP_PASSWORD", None) or "ebyj wtub qekp ngvj"

    if not smtp_password:
        _print_debug(subject, body)
        return

    msg = MIMEMultipart()
    msg["Subject"] = subject
    msg["From"] = settings.EMAIL_FROM
    msg["To"] = to_email

    msg.attach(MIMEText(body, "html" if html else "plain"))

    if attachments:
        for filename, content, mime_type in attachments:
            maintype, _, subtype = mime_type.partition("/")
            part = MIMEBase(maintype, subtype or "octet-stream")
            part.set_payload(content)
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                f'attachment; filename="{filename}"',
            )
            msg.attach(part)

    try:
        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
    except Exception as e:
        print(f"[EMAIL ERROR] {e}")
        _print_debug(subject, body)
