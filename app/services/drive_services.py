import logging
from typing import Optional

from googleapiclient.discovery import build

from app.config import get_settings, require_settings_for_drive

logger = logging.getLogger(__name__)

DEFAULT_CLIENT_STRUCTURE = {
    "0. Admin": {
        "0. IDs": [],
        "1. Signed Docs": [],
        "2. Extra": [],
    },
    "1. Initial Review": {
        "0. Intake": [],
        "1. Notes": [],
        "2. Extra": [],
    },
    "2. Working Papers": {
        "0. Essays": [],
        "1. Grades": [],
        "2. Extra": [],
    },
    "3. Formal Docs": {
        "0. Contract": ["Contrato"],
        "1. Invoices": ["Factura"],
    },
}


def _get_drive_service():
    settings = get_settings()
    require_settings_for_drive(settings)
    return build("drive", "v3", credentials=settings.drive_credentials, cache_discovery=False)


def create_folder(name: str, parent_id: str, dry_run: bool = False) -> str:
    if dry_run:
        logger.info("[DRY_RUN] Would create folder '%s' in %s", name, parent_id)
        return f"dryrun_{name}"

    drive_service = _get_drive_service()
    metadata = {
        "name": name,
        "mimeType": "application/vnd.google-apps.folder",
        "parents": [parent_id],
    }

    folder = drive_service.files().create(
        body=metadata,
        fields="id",
        supportsAllDrives=True,
    ).execute()

    return folder["id"]


def get_available_template(template_name: str) -> Optional[dict]:
    settings = get_settings()
    drive_service = _get_drive_service()

    query = (
        f"name contains '{template_name}' "
        f"and '{settings.drive_template_folder_id}' in parents "
        f"and trashed = false"
    )

    results = drive_service.files().list(
        q=query,
        fields="files(id, name)",
        supportsAllDrives=True,
        includeItemsFromAllDrives=True,
    ).execute()

    files = results.get("files", [])
    files.sort(key=lambda x: x["name"])
    return files[0] if files else None


def copy_file_to_folder(file_id: str, destination_id: str, new_name: str, dry_run: bool = False) -> None:
    if dry_run:
        logger.info(
            "[DRY_RUN] Would copy file %s to %s with new name %s",
            file_id,
            destination_id,
            new_name,
        )
        return

    drive_service = _get_drive_service()
    drive_service.files().copy(
        fileId=file_id,
        body={
            "name": new_name,
            "parents": [destination_id],
        },
        fields="id, name",
        supportsAllDrives=True,
    ).execute()


def create_recursive_structure(
    parent_id: str,
    structure: dict,
    user_id: str = "",
    dry_run: bool = False,
) -> None:
    for folder_name, content in structure.items():
        folder_id = create_folder(folder_name, parent_id, dry_run=dry_run)

        if isinstance(content, dict):
            create_recursive_structure(folder_id, content, user_id=user_id, dry_run=dry_run)
            continue

        if isinstance(content, list):
            for template_name in content:
                new_name = f"{user_id}_{template_name}.docx" if user_id else f"{template_name}.docx"

                if dry_run:
                    logger.info(
                        "[DRY_RUN] Would look up template '%s' and copy it to %s as %s",
                        template_name,
                        folder_id,
                        new_name,
                    )
                    continue

                template = get_available_template(template_name)

                if not template:
                    logger.warning("No template available for: %s", template_name)
                    continue

                copy_file_to_folder(
                    file_id=template["id"],
                    destination_id=folder_id,
                    new_name=new_name,
                    dry_run=dry_run,
                )

def create_client_folder_structure(client_name: str, user_id: str = "", dry_run: bool = False) -> str:
    settings = get_settings()

    if not dry_run:
        require_settings_for_drive(settings)

    root_folder_name = f"{user_id}_{client_name}" if user_id else client_name
    client_folder_id = create_folder(
        name=root_folder_name,
        parent_id=settings.drive_root_folder_id or "dryrun_root",
        dry_run=dry_run,
    )
    create_recursive_structure(client_folder_id, DEFAULT_CLIENT_STRUCTURE, user_id=user_id, dry_run=dry_run)
    return root_folder_name