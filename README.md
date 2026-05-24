# Image Processing FaaS

A **Function-as-a-Service** image processing platform built with Python, FastAPI, Docker, and vanilla JavaScript.  
Each processing function runs in its own isolated Docker container, demonstrating the FaaS architecture pattern.

---

## Features

| Function | Endpoint | Description |
|---|---|---|
| PNG → JPG Converter | `POST /functions/convert-png-jpg` | Converts a PNG image to JPG (quality 95) |
| Image Resizer | `POST /functions/resize-image` | Resizes any PNG/JPG to custom dimensions |

- Modern single-page frontend with drag-and-drop upload
- Each function runs in an isolated `docker run --rm` container
- Download history panel
- File validation (type + 10 MB size limit)
- FastAPI auto-generated Swagger docs at `/docs`

---

## Prerequisites

| Tool | Minimum version |
|---|---|
| Docker | 24+ |
| Docker Compose | v2 (bundled with Docker Desktop) |

> **Windows users:** Docker Desktop must be running before you start.

---

## Quick Start

```bash
# 1. Clone / enter the project directory
cd image-processing-faas

# 2. Build all images and start the backend
docker-compose up --build

# 3. Open the app
#    Frontend  →  http://localhost:8000
#    API docs  →  http://localhost:8000/docs
```

To stop:

```bash
docker-compose down
```

---

## Project Structure

```
image-processing-faas/
│
├── backend/                  # FastAPI application
│   ├── main.py               # App entry point, mounts routes & static files
│   ├── routes/
│   │   └── functions.py      # /functions/* API endpoints
│   ├── services/
│   │   ├── docker_runner.py  # Invokes FaaS containers via docker run --rm
│   │   └── file_manager.py   # Upload/output file helpers
│   ├── uploads/              # Temporary upload staging (auto-cleaned)
│   ├── outputs/              # Processed output files (served at /downloads/*)
│   ├── requirements.txt
│   └── Dockerfile
│
├── functions/                # FaaS function containers
│   ├── convert_png_jpg/
│   │   ├── function.py       # PNG → JPG conversion logic (Pillow)
│   │   └── Dockerfile
│   └── resize_image/
│       ├── function.py       # Image resize logic (Pillow LANCZOS)
│       └── Dockerfile
│
├── frontend/                 # Single-page application
│   ├── index.html
│   ├── style.css
│   └── script.js
│
├── docker-compose.yml
└── README.md
```

---

## API Reference

### `POST /functions/convert-png-jpg`

Convert a PNG image to JPG.

**Form data:**
- `file` – PNG image (max 10 MB)

**Response:**
```json
{
  "success": true,
  "message": "Image processed successfully",
  "download_url": "/downloads/<uuid>.jpg"
}
```

---

### `POST /functions/resize-image`

Resize a PNG or JPG image.

**Form data:**
- `file` – PNG or JPG image (max 10 MB)
- `width` – Target width in pixels (1–10 000)
- `height` – Target height in pixels (1–10 000)

**Response:**
```json
{
  "success": true,
  "message": "Image processed successfully",
  "download_url": "/downloads/<uuid>.jpg"
}
```

---

### `GET /functions/history`

Returns a list of all processed files available for download.

---

## How the FaaS Architecture Works

```
Browser
  │
  │  POST /functions/convert-png-jpg  (multipart/form-data)
  ▼
FastAPI Backend
  │
  │  1. Validates & saves the uploaded file to ./outputs/
  │  2. Runs:
  │       docker run --rm \
  │         -v <outputs_dir>:/data \
  │         -e INPUT_FILE=<uuid>.png \
  │         -e OUTPUT_FILE=<uuid>.jpg \
  │         faas-convert-png-jpg
  │  3. Container reads /data/<INPUT_FILE>, writes /data/<OUTPUT_FILE>, exits
  │  4. Backend returns { download_url: "/downloads/<uuid>.jpg" }
  ▼
Browser downloads the processed file
```

Each container is:
- **Isolated** – no network access, only the shared `/data` volume
- **Ephemeral** – removed automatically after execution (`--rm`)
- **Independent** – can be updated or replaced without touching the backend

---

## Development (without Docker)

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

> The Docker-based function execution still requires Docker to be running.  
> The backend will call `docker run` for each processing request.

---

## Troubleshooting

| Problem | Solution |
|---|---|
| `Cannot connect to Docker daemon` | Make sure Docker Desktop is running |
| `image not found: faas-convert-png-jpg` | Run `docker-compose up --build` to build function images |
| Port 8000 already in use | Change the port mapping in `docker-compose.yml` |
| File not downloading | Check that `./backend/outputs/` is writable |
