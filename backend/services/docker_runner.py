"""
docker_runner.py
~~~~~~~~~~~~~~~~
Invokes FaaS Docker containers using subprocess (thread-pool) for
maximum compatibility on Windows with Docker Desktop.

Each container:
  - Gets the shared output directory bind-mounted as /data
  - Reads INPUT_FILE from /data, writes OUTPUT_FILE to /data
  - Is removed automatically after execution (--rm)
"""

import asyncio
import logging
import os
import shutil
import subprocess
import uuid
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)

BASE_DIR   = os.path.dirname(os.path.dirname(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")

IMAGE_CONVERT = "faas-convert-png-jpg"
IMAGE_RESIZE  = "faas-resize-image"

# Thread pool for blocking subprocess calls
_executor = ThreadPoolExecutor(max_workers=4)


def _output_path(suffix: str) -> tuple[str, str]:
    """Return (absolute_path, filename) for a new output file."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{suffix}"
    return os.path.join(OUTPUT_DIR, filename), filename


def _docker_volume_path(path: str) -> str:
    """
    Convert a Windows absolute path to the format Docker Desktop expects
    for bind mounts, e.g.:
        C:\\Dev project\\...\\outputs  →  //c/Dev project/.../outputs
    This avoids issues with backslashes and drive letters on Windows.
    """
    # Normalise separators
    path = path.replace("\\", "/")
    # Convert  C:/foo  →  //c/foo
    if len(path) >= 2 and path[1] == ":":
        drive = path[0].lower()
        path = f"//{drive}{path[2:]}"
    return path


def _run_docker_sync(cmd: list[str], timeout: int = 120) -> None:
    """
    Execute a Docker command synchronously (called from a thread).
    Raises RuntimeError with full stdout+stderr on failure.
    """
    logger.info("Docker command: %s", " ".join(f'"{c}"' if " " in c else c for c in cmd))
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(
            "Docker executable not found. "
            "Make sure Docker Desktop is running and 'docker' is on your PATH."
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"Docker container timed out after {timeout}s.") from exc

    if result.stdout.strip():
        logger.info("[container stdout]\n%s", result.stdout.strip())
    if result.stderr.strip():
        logger.info("[container stderr]\n%s", result.stderr.strip())

    if result.returncode != 0:
        raise RuntimeError(
            f"Container exited with code {result.returncode}.\n"
            f"stdout: {result.stdout.strip()}\n"
            f"stderr: {result.stderr.strip()}"
        )


async def _run_docker(cmd: list[str], timeout: int = 120) -> None:
    """Run a Docker command in a thread so the event loop stays unblocked."""
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(_executor, _run_docker_sync, cmd, timeout)


async def run_convert_png_jpg(input_path: str) -> str:
    """
    Spin up the convert-png-jpg container and return the output filename.
    """
    output_path, output_filename = _output_path(".jpg")
    input_filename = os.path.basename(input_path)

    # Stage the input file into OUTPUT_DIR so one volume covers both I/O
    staged_input = os.path.join(OUTPUT_DIR, input_filename)
    shutil.copy2(input_path, staged_input)

    # Docker Desktop on Windows needs the path in Unix-style //drive/... format
    volume_src = _docker_volume_path(OUTPUT_DIR)

    cmd = [
        "docker", "run", "--rm",
        "-v", f"{volume_src}:/data",
        "-e", f"INPUT_FILE={input_filename}",
        "-e", f"OUTPUT_FILE={output_filename}",
        IMAGE_CONVERT,
    ]

    try:
        await _run_docker(cmd)
    finally:
        try:
            os.remove(staged_input)
        except OSError:
            pass

    if not os.path.exists(output_path):
        raise RuntimeError(
            "Container finished but the expected output file was not found. "
            f"Expected: {output_path}"
        )

    return output_filename


async def run_resize_image(input_path: str, width: int, height: int) -> str:
    """
    Spin up the resize-image container and return the output filename.
    """
    ext = os.path.splitext(input_path)[1].lower() or ".jpg"
    output_path, output_filename = _output_path(ext)
    input_filename = os.path.basename(input_path)

    staged_input = os.path.join(OUTPUT_DIR, input_filename)
    shutil.copy2(input_path, staged_input)

    volume_src = _docker_volume_path(OUTPUT_DIR)

    cmd = [
        "docker", "run", "--rm",
        "-v", f"{volume_src}:/data",
        "-e", f"INPUT_FILE={input_filename}",
        "-e", f"OUTPUT_FILE={output_filename}",
        "-e", f"WIDTH={width}",
        "-e", f"HEIGHT={height}",
        IMAGE_RESIZE,
    ]

    try:
        await _run_docker(cmd)
    finally:
        try:
            os.remove(staged_input)
        except OSError:
            pass

    if not os.path.exists(output_path):
        raise RuntimeError(
            "Container finished but the expected output file was not found. "
            f"Expected: {output_path}"
        )

    return output_filename
