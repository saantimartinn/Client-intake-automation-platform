import email
import html
import imaplib
import logging
import re
from typing import List, Tuple

from app.config import get_settings

logger = logging.getLogger(__name__)


def extract_body(msg: email.message.Message) -> str:
    body = ""

    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            disposition = str(part.get("Content-Disposition", "")).lower()

            if "attachment" in disposition:
                continue

            if content_type == "text/plain":
                payload = part.get_payload(decode=True)
                if payload:
                    body = payload.decode(errors="ignore")
                    break

            if content_type == "text/html" and not body:
                payload = part.get_payload(decode=True)
                if payload:
                    html_content = payload.decode(errors="ignore")
                    body = re.sub(r"<[^>]+>", "", html.unescape(html_content))
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            decoded = payload.decode(errors="ignore")
            if msg.get_content_type() == "text/plain":
                body = decoded
            else:
                body = re.sub(r"<[^>]+>", "", html.unescape(decoded))

    return body.strip()


def fetch_new_messages(last_uid: bytes | None) -> Tuple[imaplib.IMAP4_SSL, List[bytes]]:
    settings = get_settings()

    if not settings.email_user or not settings.email_pass:
        raise RuntimeError("Gmail credentials are missing")

    mail = imaplib.IMAP4_SSL(settings.imap_server)
    mail.login(settings.email_user, settings.email_pass)
    mail.select("inbox")

    criteria = f"(UID {int(last_uid.decode()) + 1}:*)" if last_uid else "ALL"
    status, data = mail.uid("search", None, criteria)

    if status != "OK":
        logger.warning("IMAP search failed with status=%s", status)
        return mail, []

    new_uids = (data[0] or b"").split()
    return mail, new_uids


def fetch_message(mail: imaplib.IMAP4_SSL, uid: bytes):
    result, msg_data = mail.uid("fetch", uid, "(BODY.PEEK[])")

    if result != "OK" or not msg_data or not msg_data[0]:
        raise RuntimeError(f"Error fetching email UID={uid.decode(errors='ignore')}")

    return email.message_from_bytes(msg_data[0][1])