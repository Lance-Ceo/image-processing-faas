import os
import uuid
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")


async def save_upload(content: bytes, original_filename: str) -> str:
    """
    Persist uploaded bytes to the uploads directory.
    Returns the absolute path of the saved file.
    """
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    ext = os.path.splitext(original_filename)[1].lower()
    unique_name = f"{uuid.uuid4().hex}{ext}"
    dest = os.path.join(UPLOAD_DIR, unique_name)
    with open(dest, "wb") as fh:
        fh.write(content)
    logger.debug("Saved upload to %s (%d bytes)", dest, len(content))
    return dest


def cleanup_upload(path: str) -> None:
    """Remove a temporary upload file."""
    try:
        if os.path.exists(path):
            os.remove(path)
            logger.debug("Removed upload file: %s", path)
    except OSError as exc:
        logger.warning("Could not remove upload file %s: %s", path, exc)


def get_download_history() -> list[dict]:
    """
    Return metadata for all files currently in the outputs directory,
    sorted newest-first.
    """
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    entries = []
    for fname in os.listdir(OUTPUT_DIR):
        fpath = os.path.join(OUTPUT_DIR, fname)
        if os.path.isfile(fpath):
            stat = os.stat(fpath)
            entries.append(
                {
                    "filename": fname,
                    "download_url": f"/downloads/{fname}",
                    "size_bytes": stat.st_size,
                    "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat(),
                }
            )
    entries.sort(key=lambda e: e["created_at"], reverse=True)
    return entries
