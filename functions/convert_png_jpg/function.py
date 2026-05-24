"""
FaaS Function: PNG → JPG Converter
====================================
Reads INPUT_FILE from /data, converts it to JPG, writes OUTPUT_FILE to /data.

Environment variables:
  INPUT_FILE  – source filename inside /data
  OUTPUT_FILE – destination filename inside /data
"""

import os
import sys
import logging

from PIL import Image

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("convert_png_jpg")

DATA_DIR = "/data"


def main() -> None:
    input_file = os.environ.get("INPUT_FILE")
    output_file = os.environ.get("OUTPUT_FILE")

    if not input_file or not output_file:
        logger.error("INPUT_FILE and OUTPUT_FILE environment variables are required.")
        sys.exit(1)

    input_path = os.path.join(DATA_DIR, input_file)
    output_path = os.path.join(DATA_DIR, output_file)

    if not os.path.exists(input_path):
        logger.error("Input file not found: %s", input_path)
        sys.exit(1)

    logger.info("Opening image: %s", input_path)
    with Image.open(input_path) as img:
        # Convert palette / RGBA modes to RGB before saving as JPEG
        if img.mode in ("RGBA", "P", "LA"):
            logger.info("Converting mode %s → RGB", img.mode)
            background = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "P":
                img = img.convert("RGBA")
            background.paste(img, mask=img.split()[-1] if img.mode in ("RGBA", "LA") else None)
            img = background
        elif img.mode != "RGB":
            img = img.convert("RGB")

        logger.info("Saving JPG to: %s", output_path)
        img.save(output_path, format="JPEG", quality=95, optimize=True)

    logger.info("Conversion complete. Output: %s", output_path)


if __name__ == "__main__":
    main()
