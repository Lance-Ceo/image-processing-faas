# ── FaaS Function: Image Resizer ─────────────────────────────────────────────
FROM python:3.12-slim

LABEL maintainer="image-processing-faas"
LABEL function="resize-image"

RUN apt-get update && apt-get install -y --no-install-recommends \
        libjpeg-dev \
        zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir Pillow==10.3.0

WORKDIR /app
COPY function.py .

VOLUME ["/data"]

CMD ["python", "function.py"]
