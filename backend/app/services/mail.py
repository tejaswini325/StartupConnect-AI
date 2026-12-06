"""Test-send safety. The ONLY permitted destination is the user's own profile email.

No code path accepts a founder address (none are stored). If SMTP isn't configured the send is
SIMULATED: nothing leaves the server and the result is labelled as such everywhere.
"""
import smtplib
from email.message import EmailMessage
from typing import NamedTuple

from email_validator import EmailNotValidError, validate_email

from app.core.config import Settings, get_settings


class RecipientError(Exception):
    pass


class MailResult(NamedTuple):
    status: str  # sent | simulated | failed
    note: str


def smtp_configured(s: Settings | None = None) -> bool:
    s = s or get_settings()
    return bool(s.smtp_host and s.smtp_from)


def normalise(addr: str) -> str:
    try:
        return validate_email(addr.strip(), check_deliverability=False).normalized.lower()
    except EmailNotValidError:
        raise RecipientError("Enter a valid email address.")


def require_own_address(profile_email: str, recipient: str) -> str:
    """Raises RecipientError unless `recipient` is exactly the user's own saved email."""
    if not (profile_email or "").strip():
        raise RecipientError("Add your email address in My Profile first. Test emails can only go to your own address.")
    if not (recipient or "").strip():
        raise RecipientError("Recipient is required.")
    if normalise(recipient) != normalise(profile_email):
        raise RecipientError("Test emails can only be sent to your own email address (the one saved in My Profile). Founders are never emailed.")
    return normalise(profile_email)


def send_test(recipient: str, subject: str, body: str) -> MailResult:
    s = get_settings()
    if not smtp_configured(s):
        return MailResult("simulated", "SMTP is not configured, so this was simulated. No email was sent.")
    msg = EmailMessage()
    msg["From"], msg["To"] = s.smtp_from, recipient
    msg["Subject"] = f"[StartupConnect TEST] {subject}"
    msg.set_content(body + "\n\n--\nThis is a test copy sent only to you by StartupConnect. No founder received this email.")
    try:
        if s.smtp_port == 465:
            server = smtplib.SMTP_SSL(s.smtp_host, s.smtp_port, timeout=15)
        else:
            server = smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=15)
            if s.smtp_port != 25:
                server.starttls()
        with server:
            if s.smtp_user:
                server.login(s.smtp_user, s.smtp_password)
            server.send_message(msg, to_addrs=[recipient])
    except Exception as e:  # never include credentials or server replies in the note
        return MailResult("failed", f"The test email could not be sent ({type(e).__name__}). Check your SMTP settings.")
    return MailResult("sent", "Test email sent to your own address.")
