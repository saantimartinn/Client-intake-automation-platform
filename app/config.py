import json
import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from google.auth import default
from google.cloud import secretmanager
from google.oauth2 import service_account

SCOPES = ["https://www.googleapis.com/auth/drive"]


@dataclass
class Settings:
    dry_run: bool
    log_level: str
    gcs_bucket_name: str | None
    local_state_dir: str
    imap_server: str

    email_log_object: str
    drive_log_object: str
    last_uid_object: str

    secret_name: str | None
    secret_config: dict[str, Any]

    notion_token: str | None
    database_id: str | None

    email_user: str | None
    email_pass: str | None
    allowed_sender: str | None

    drive_template_folder_id: str | None
    drive_root_folder_id: str | None
    drive_credentials: service_account.Credentials | None


def _read_secret_payload(secret_name: str) -> dict[str, Any]:
    credentials, _ = default()
    sm_client = secretmanager.SecretManagerServiceClient(credentials=credentials)
    response = sm_client.access_secret_version(request={"name": secret_name})
    secret_payload = response.payload.data.decode("UTF-8")
    return json.loads(secret_payload)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    dry_run = os.environ.get("DRY_RUN", "0") == "1"
    secret_name = os.environ.get("GCP_SECRET_NAME")

    secret_config: dict[str, Any] = {}
    if secret_name:
        secret_config = _read_secret_payload(secret_name)

    google_drive_config = secret_config.get("google_drive", {})
    drive_credentials = None
    service_account_info = google_drive_config.get("service_account")

    if service_account_info:
        drive_credentials = service_account.Credentials.from_service_account_info(
            service_account_info,
            scopes=SCOPES,
        )

    return Settings(
        dry_run=dry_run,
        log_level=os.environ.get("LOG_LEVEL", "INFO"),
        gcs_bucket_name=os.environ.get("GCS_BUCKET_NAME"),
        local_state_dir=os.environ.get("LOCAL_STATE_DIR", ".local_state"),
        imap_server=os.environ.get("IMAP_SERVER", "imap.gmail.com"),
        email_log_object=os.environ.get("EMAIL_LOG_OBJECT", "logs/email_to_notion.json"),
        drive_log_object=os.environ.get("DRIVE_LOG_OBJECT", "logs/notion_to_drive.json"),
        last_uid_object=os.environ.get("LAST_UID_OBJECT", "state/last_imap_uid.txt"),
        secret_name=secret_name,
        secret_config=secret_config,
        notion_token=secret_config.get("notion", {}).get("token"),
        database_id=secret_config.get("notion", {}).get("database_id"),
        email_user=secret_config.get("gmail", {}).get("email"),
        email_pass=secret_config.get("gmail", {}).get("app_password"),
        allowed_sender=secret_config.get("config", {}).get("remitente"),
        drive_template_folder_id=google_drive_config.get("plantillas_id"),
        drive_root_folder_id=google_drive_config.get("folder_id"),
        drive_credentials=drive_credentials,
    )


def require_settings_for_email_flow(settings: Settings) -> None:
    missing = []

    if not settings.email_user:
        missing.append("gmail.email")
    if not settings.email_pass:
        missing.append("gmail.app_password")
    if not settings.allowed_sender:
        missing.append("config.remitente")
    if not settings.gcs_bucket_name and not settings.dry_run:
        missing.append("GCS_BUCKET_NAME (or use DRY_RUN=1/local state)")

    if missing:
        raise RuntimeError(
            "Email flow is not configured. Missing: " + ", ".join(missing)
        )


def require_settings_for_notion(settings: Settings) -> None:
    missing = []

    if not settings.notion_token:
        missing.append("notion.token")
    if not settings.database_id:
        missing.append("notion.database_id")

    if missing:
        raise RuntimeError(
            "Notion integration is not configured. Missing: " + ", ".join(missing)
        )


def require_settings_for_drive(settings: Settings) -> None:
    missing = []

    if not settings.drive_root_folder_id:
        missing.append("google_drive.folder_id")
    if not settings.drive_template_folder_id:
        missing.append("google_drive.plantillas_id")
    if not settings.drive_credentials:
        missing.append("google_drive.service_account")

    if missing:
        raise RuntimeError(
            "Google Drive integration is not configured. Missing: " + ", ".join(missing)
        )