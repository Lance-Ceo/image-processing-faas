import os
import logging
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse

from services.docker_runner import run_convert_png_jpg, run_resize_image
from services.file_manager import save_upload, cleanup_upload, get_download_history

logger = logging.getLogger(__name__)

router = APIRouter()

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def _validate_upload(file: UploadFile, allowed_types: list[str]) -> None:
    """Validate file extension and content type."""
    ext = os.path.splitext(file.filename or "")[1].lower().lstrip(".")
    if ext not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '.{ext}'. Allowed: {allowed_types}",
        )


@router.post("/convert-png-jpg")
async def convert_png_to_jpg(file: UploadFile = File(...)):
    """
    Convert a PNG image to JPG format.

    - Accepts PNG uploads only.
    - Returns a download URL for the converted JPG.
    """
    _validate_upload(file, ["png"])

    # Read and size-check
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File exceeds 10 MB limit.")

    upload_path = await save_upload(content, file.filename)
    logger.info("Saved upload: %s", upload_path)

    try:
        output_filename = await run_convert_png_jpg(upload_path)
    except Exception as exc:
        logger.error("Conversion failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Processing error: {exc}") from exc
    finally:
        cleanup_upload(upload_path)

    logger.info("Conversion complete: %s", output_filename)
    return JSONResponse(
        content={
            "success": True,
            "message": "Image processed successfully",
            "download_url": f"/downloads/{output_filename}",
        }
    )


@router.post("/resize-image")
async def resize_image(
    file: UploadFile = File(...),
    width: int = Form(...),
    height: int = Form(...),
):
    """
    Resize an image to the specified width and height.

    - Accepts PNG or JPG uploads.
    - Returns a download URL for the resized image.
    """
    _validate_upload(file, ["png", "jpg", "jpeg"])

    if width <= 0 or height <= 0:
        raise HTTPException(status_code=400, detail="Width and height must be positive integers.")
    if width > 10000 or height > 10000:
        raise HTTPException(status_code=400, detail="Width and height must not exceed 10000 px.")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File exceeds 10 MB limit.")

    upload_path = await save_upload(content, file.filename)
    logger.info("Saved upload: %s", upload_path)

    try:
        output_filename = await run_resize_image(upload_path, width, height)
    except Exception as exc:
        logger.error("Resize failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Processing error: {exc}") from exc
    finally:
        cleanup_upload(upload_path)

    logger.info("Resize complete: %s", output_filename)
    return JSONResponse(
        content={
            "success": True,
            "message": "Image processed successfully",
            "download_url": f"/downloads/{output_filename}",
        }
    )


@router.get("/history")
async def download_history():
    """Return a list of previously processed files available for download."""
    files = get_download_history()
    return JSONResponse(content={"success": True, "files": files})
