# =============================================================================
# Stage 1: Build React + TypeScript + Vite frontend
# =============================================================================
FROM node:22-alpine AS frontend-builder

WORKDIR /build/web/frontend
COPY web/frontend/package.json web/frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY web/frontend/ ./
RUN npm run build

# =============================================================================
# Stage 2: Production FastAPI + Tesseract OCR + SPA runtime
# =============================================================================
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    APP_HOST=0.0.0.0 \
    APP_PORT=8000 \
    DATA_DIR=/data \
    SQLITE_DB_PATH=/data/atsresume.db

# Install system dependencies for OCR (Tesseract) and PDF rendering (Poppler)
RUN apt-get update && apt-get install -y --no-install-recommends \
      tesseract-ocr \
      tesseract-ocr-eng \
      poppler-utils \
      curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user (UID/GID 1000) for Kubernetes pod security compliance
RUN groupadd -g 1000 appgroup && useradd -u 1000 -g appgroup -m -s /usr/sbin/nologin appuser

WORKDIR /app

# Install Python dependencies first for better layer caching
COPY web/backend/requirements.txt ./web/backend/requirements.txt
RUN pip install --upgrade pip && pip install -r ./web/backend/requirements.txt

# Copy backend, shared schemas/prompts/sample data, privacy policy, and built SPA
COPY web/backend/app ./web/backend/app
COPY shared ./shared
COPY documentation/PRIVACY_POLICY.md ./documentation/PRIVACY_POLICY.md
COPY --from=frontend-builder /build/web/frontend/dist ./web/frontend/dist

# Ensure writable data directory owned by non-root user
RUN mkdir -p /data/uploads /data/exports && chown -R appuser:appgroup /app /data

USER 1000:1000
WORKDIR /app/web/backend

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD curl -fsS http://127.0.0.1:8000/api/health || exit 1

# Single worker required while using SQLite local persistence
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--proxy-headers", "--forwarded-allow-ips", "*"]
