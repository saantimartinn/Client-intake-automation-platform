import logging
from pathlib import Path
from typing import Optional

from google.auth import default
from google.cloud import storage

from app.config import get_settings

logger = logging.getLogger(__name__)


def _local_path(object_name: str) -> Path:
    settings = get_settings()
    base = Path(settings.local_state_dir)
    path = base / object_name
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _should_use_local_storage() -> bool:
    settings = get_settings()
    return settings.dry_run or not settings.gcs_bucket_name


def _get_storage_client() -> storage.Client:
    credentials, _ = default()
    return storage.Client(credentials=credentials)


def save_text(object_name: str, content: str, bucket_name: Optional[str] = None) -> None:
    settings = get_settings()

    if _should_use_local_storage():
        path = _local_path(object_name)
        path.write_text(content, encoding="utf-8")
        logger.info("Saved local state file: %s", path)
        return

    bucket = _get_storage_client().bucket(bucket_name or settings.gcs_bucket_name)
    blob = bucket.blob(object_name)
    blob.upload_from_string(content, content_type="application/json; charset=utf-8")
    logger.info("Saved object to GCS: %s", object_name)


def read_text(object_name: str, bucket_name: Optional[str] = None) -> Optional[str]:
    settings = get_settings()

    if _should_use_local_storage():
        path = _local_path(object_name)
        if not path.exists():
            return None
        return path.read_text(encoding="utf-8")

    bucket = _get_storage_client().bucket(bucket_name or settings.gcs_bucket_name)
    blob = bucket.blob(object_name)

    if not blob.exists():
        return None

    return blob.download_as_text()