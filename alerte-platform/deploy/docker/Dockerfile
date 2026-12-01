# ALERTE "application" image: FastAPI API + React interface (served by the API) + Tesseract (OCR fra/eng/ara).
# Build from alerte-platform/ :  docker build -f deploy/docker/Dockerfile -t alerte-app .
# The AI MODELS are NOT in this image: they are reached by URL (ALERTE_LLM_BASE_URL, ALERTE_EMBED_BASE_URL).
# STATUS: written from the repository files; the full build has not been run in this environment (see backend/README.md, section 11).

FROM node:22-slim AS web
WORKDIR /src/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim AS app
RUN apt-get update && apt-get install -y --no-install-recommends \
        tesseract-ocr tesseract-ocr-fra tesseract-ocr-eng tesseract-ocr-ara \
        libpango-1.0-0 libpangoft2-1.0-0 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
# The API serves frontend/dist when the folder exists (backend/app/main.py): same relative layout as in the repository.
COPY --from=web /src/frontend/dist /app/frontend/dist
# Persistent data lives in a volume (never in the image); OCR uses the languages installed above.
ENV ALERTE_DATA_DIR=/data \
    ALERTE_LOG_JSON=true \
    PYTHONUNBUFFERED=1
VOLUME ["/data"]
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=4).status==200 else 1)"
CMD ["python", "-m", "uvicorn", "app.main:app_factory", "--factory", "--host", "0.0.0.0", "--port", "8000"]
