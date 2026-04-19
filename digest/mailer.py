from __future__ import annotations

import logging
import smtplib
from email.header import Header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr, formatdate

from .config import SMTPConfig

logger = logging.getLogger(__name__)


def send(subject: str, html: str, plain: str, smtp: SMTPConfig) -> None:
    """Send a multipart/alternative email via SMTP.

    Port 465 → SMTP_SSL; otherwise plain SMTP + STARTTLS.
    Raises on auth/connect failure so callers can exit non-zero.
    """
    msg = MIMEMultipart("alternative")
    msg["Subject"] = Header(subject, "utf-8")
    msg["From"] = formataddr(("US Morning Digest", smtp.mail_from or ""))
    msg["To"] = ", ".join(smtp.mail_to)
    msg["Date"] = formatdate(localtime=True)

    msg.attach(MIMEText(plain, "plain", "utf-8"))
    msg.attach(MIMEText(html, "html", "utf-8"))

    if smtp.port == 465:
        client = smtplib.SMTP_SSL(smtp.host, smtp.port, timeout=30)
    else:
        client = smtplib.SMTP(smtp.host, smtp.port, timeout=30)
        client.starttls()

    try:
        client.login(smtp.user, smtp.password)
        client.sendmail(smtp.mail_from, smtp.mail_to, msg.as_string())
        logger.info("Email sent to %s", ", ".join(smtp.mail_to))
    finally:
        try:
            client.quit()
        except Exception:
            pass
