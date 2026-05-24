# ── FaaS Function: PNG → JPG Converter ──────────────────────────────────────
FROM python:3.12-slim

LABEL maintainer="image-processing-faas"
LABEL function="convert-png-jpg"

# Install Pillow dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
        libjpeg-dev \
        zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir Pillow==10.3.0

WORKDIR /app
COPY function.py .

# /data is the shared volume mount point
VOLUME ["/data"]

CMD ["python", "function.py"]
