import json
import logging
from datetime import datetime, timezone

from app.config import get_settings, require_settings_for_email_flow
from app.services.gcs_service import read_text, save_text
from app.services.gmail_service import extract_body, fetch_message, fetch_new_messages
from app.services.notion_service import create_lead_if_missing
from app.utils.parsers import extract_contact_data, is_spam_or_irrelevant

logger = logging.getLogger(__name__)


def run_email_to_notion() -> dict:
    settings = get_settings()
    require_settings_for_email_flow(settings)

    ignored_senders: list[str] = []
    errors: list[str] = []
    created_pages: list[str] = []

    last_uid_text = read_text(settings.last_uid_object)
    last_uid = last_uid_text.strip().encode() if last_uid_text else None

    mail = None
    new_uids: list[bytes] = []

    try:
        mail, new_uids = fetch_new_messages(last_uid)

        if not new_uids:
            return {
                "flow": "email_to_notion",
                "processed": 0,
                "created": 0,
                "ignored": [],
                "errors": [],
                "created_pages": [],
            }

        for uid in new_uids:
            try:
                msg = fetch_message(mail, uid)
                sender = msg.get("From", "")

                allowed_sender = settings.allowed_sender or ""
                if allowed_sender.lower() not in sender.lower():
                    ignored_senders.append(sender)
                    continue

                body = extract_body(msg)

                if is_spam_or_irrelevant(body):
                    continue

                data = extract_contact_data(body, datetime.now(timezone.utc).date().isoformat())
                page_name = create_lead_if_missing(
                    data=data,
                    email_uid=uid.decode(errors="ignore"),
                    dry_run=settings.dry_run,
                )

                if page_name:
                    created_pages.append(page_name)

            except Exception as exc:
                uid_text = uid.decode(errors="ignore")
                logger.exception("Error processing UID=%s", uid_text)
                errors.append(f"{uid_text}: {exc}")

        max_uid = max(new_uids, key=lambda x: int(x))
        save_text(settings.last_uid_object, max_uid.decode())

        save_text(
            settings.email_log_object,
            json.dumps(
                {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "new_uids": [u.decode(errors="ignore") for u in new_uids],
                    "ignored_senders": ignored_senders,
                    "errors": errors,
                    "created_pages": created_pages,
                    "last_uid": max_uid.decode(errors="ignore"),
                },
                ensure_ascii=False,
                indent=2,
            ),
        )

        return {
            "flow": "email_to_notion",
            "processed": len(new_uids),
            "created": len(created_pages),
            "ignored": ignored_senders,
            "errors": errors,
            "created_pages": created_pages,
        }

    finally:
        if mail is not None:
            try:
                mail.logout()
            except Exception:
                logger.warning("Could not logout cleanly from IMAP", exc_info=True)