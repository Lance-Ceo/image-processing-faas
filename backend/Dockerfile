# ── FastAPI Backend ───────────────────────────────────────────────────────────
FROM python:3.12-slim

LABEL maintainer="image-processing-faas"

# Install Docker CLI so the backend can invoke sibling containers
RUN apt-get update && apt-get install -y --no-install-recommends \
        docker.io \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Create runtime directories
RUN mkdir -p uploads outputs

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
