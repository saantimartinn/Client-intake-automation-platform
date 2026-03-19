import logging
from typing import Dict, List, Optional

from notion_client import Client

from app.config import get_settings, require_settings_for_notion

logger = logging.getLogger(__name__)


def _get_notion_client() -> Client:
    settings = get_settings()
    require_settings_for_notion(settings)
    return Client(auth=settings.notion_token)


def create_lead_if_missing(data: Dict[str, str], email_uid: str, dry_run: bool = False) -> Optional[str]:
    settings = get_settings()

    page_name = data.get("Nombre") or "Sin nombre"

    if dry_run:
        logger.info(
            "[DRY_RUN] Would check for existing Email UID %s and create Notion page for %s",
            email_uid,
            page_name,
        )
        return page_name

    notion = _get_notion_client()

    results = notion.databases.query(
        database_id=settings.database_id,
        filter={"property": "Email UID", "rich_text": {"equals": str(email_uid)}},
    )

    if results.get("results"):
        logger.info("Email UID %s already exists in Notion. Skipping.", email_uid)
        return None

    notion.pages.create(
        parent={"database_id": settings.database_id},
        properties={
            "Nombre": {"title": [{"text": {"content": page_name}}]},
            "Email": {"email": data.get("Correo electrónico") or None},
            "Phone": {"phone_number": data.get("Telefono") or None},
            "Carpeta Creada": {"checkbox": False},
            "comentario": {"rich_text": [{"text": {"content": data.get("Mensaje") or ""}}]},
            "Contact date": {"date": {"start": data.get("Contact_date")}},
            "Email UID": {"rich_text": [{"text": {"content": str(email_uid)}}]},
        },
    )

    return page_name


def get_pending_clients() -> List[dict]:
    settings = get_settings()
    notion = _get_notion_client()

    response = notion.databases.query(
        database_id=settings.database_id,
        filter={
            "and": [
                {"property": "IN?", "status": {"equals": "INSIDE"}},
                {"property": "Carpeta Creada", "checkbox": {"equals": False}},
            ]
        },
    )
    return response.get("results", [])


def mark_folder_created(page_id: str, dry_run: bool = False) -> None:
    notion = _get_notion_client()

    if dry_run:
        logger.info("[DRY_RUN] Would mark Notion page %s as folder created", page_id)
        return

    notion.pages.update(
        page_id=page_id,
        properties={"Carpeta Creada": {"checkbox": True}},
    )