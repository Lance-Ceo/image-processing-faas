"""
FaaS Function: Image Resizer
==============================
Reads INPUT_FILE from /data, resizes it, writes OUTPUT_FILE to /data.

Environment variables:
  INPUT_FILE  – source filename inside /data
  OUTPUT_FILE – destination filename inside /data
  WIDTH       – target width in pixels (integer)
  HEIGHT      – target height in pixels (integer)
"""

import os
import sys
import logging

from PIL import Image

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("resize_image")

DATA_DIR = "/data"


def main() -> None:
    input_file = os.environ.get("INPUT_FILE")
    output_file = os.environ.get("OUTPUT_FILE")
    width_str = os.environ.get("WIDTH")
    height_str = os.environ.get("HEIGHT")

    if not all([input_file, output_file, width_str, height_str]):
        logger.error("INPUT_FILE, OUTPUT_FILE, WIDTH, and HEIGHT are all required.")
        sys.exit(1)

    try:
        width = int(width_str)
        height = int(height_str)
    except ValueError:
        logger.error("WIDTH and HEIGHT must be integers. Got: %s, %s", width_str, height_str)
        sys.exit(1)

    if width <= 0 or height <= 0:
        logger.error("WIDTH and HEIGHT must be positive. Got: %d, %d", width, height)
        sys.exit(1)

    input_path = os.path.join(DATA_DIR, input_file)
    output_path = os.path.join(DATA_DIR, output_file)

    if not os.path.exists(input_path):
        logger.error("Input file not found: %s", input_path)
        sys.exit(1)

    logger.info("Opening image: %s", input_path)
    with Image.open(input_path) as img:
        original_mode = img.mode
        logger.info(
            "Original size: %dx%d, mode: %s → target: %dx%d",
            img.width, img.height, original_mode, width, height,
        )

        resized = img.resize((width, height), Image.LANCZOS)

        # Determine output format from extension
        ext = os.path.splitext(output_file)[1].lower()
        fmt_map = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG"}
        fmt = fmt_map.get(ext, "JPEG")

        # JPEG cannot store alpha channel
        if fmt == "JPEG" and resized.mode in ("RGBA", "P", "LA"):
            background = Image.new("RGB", resized.size, (255, 255, 255))
            if resized.mode == "P":
                resized = resized.convert("RGBA")
            background.paste(resized, mask=resized.split()[-1] if resized.mode in ("RGBA", "LA") else None)
            resized = background
        elif fmt == "JPEG" and resized.mode != "RGB":
            resized = resized.convert("RGB")

        save_kwargs = {"format": fmt, "optimize": True}
        if fmt == "JPEG":
            save_kwargs["quality"] = 95

        logger.info("Saving resized image to: %s (format=%s)", output_path, fmt)
        resized.save(output_path, **save_kwargs)

    logger.info("Resize complete. Output: %s", output_path)


if __name__ == "__main__":
    main()
