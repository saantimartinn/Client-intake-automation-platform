import json
import logging
from datetime import datetime, timezone

from app.config import get_settings
from app.services.drive_services import create_client_folder_structure
from app.services.gcs_service import save_text
from app.services.notion_service import get_pending_clients, mark_folder_created

logger = logging.getLogger(__name__)


def _extract_client_name(properties: dict) -> str:
    title_items = properties.get("Nombre", {}).get("title", [])
    if not title_items:
        return "Unnamed Client"

    first = title_items[0]
    return (
        first.get("plain_text")
        or first.get("text", {}).get("content")
        or "Unnamed Client"
    )


def _extract_user_id(properties: dict) -> str:
    unique_id_property = properties.get("ID", {})

    if unique_id_property.get("type") != "unique_id":
        return ""

    unique_id = unique_id_property.get("unique_id") or {}
    prefix = unique_id.get("prefix", "") or ""
    number = unique_id.get("number")

    if number is None:
        return ""

    return f"{prefix}{number}"


def run_notion_to_drive() -> dict:
    settings = get_settings()

    clients = get_pending_clients()
    processed_clients: list[str] = []
    created_folders: list[str] = []
    errors: list[str] = []

    for client in clients:
        properties = client.get("properties", {})
        name = _extract_client_name(properties)
        user_id = _extract_user_id(properties)

        try:
            created_name = create_client_folder_structure(
                client_name=name,
                user_id=user_id,
                dry_run=settings.dry_run,
            )
            mark_folder_created(client["id"], dry_run=settings.dry_run)
            processed_clients.append(name)
            created_folders.append(created_name)

        except Exception as exc:
            logger.exception("Error provisioning client %s", name)
            errors.append(f"{name}: {exc}")

    save_text(
        settings.drive_log_object,
        json.dumps(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "processed_clients": processed_clients,
                "created_folders": created_folders,
                "errors": errors,
            },
            ensure_ascii=False,
            indent=2,
        ),
    )

    return {
        "flow": "notion_to_drive",
        "processed": len(processed_clients),
        "created_folders": created_folders,
        "errors": errors,
    }