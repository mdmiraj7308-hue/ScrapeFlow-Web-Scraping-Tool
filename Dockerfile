# Stage 1 — build React frontend
FROM node:22-alpine AS frontend-build

WORKDIR /frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./
# Same-origin API in production (FastAPI serves static + /api)
ENV VITE_API_URL=
RUN npm run build

# Stage 2 — Python API + static assets
FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libxml2-dev \
    libxslt-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY src/ ./src/
COPY --from=frontend-build /frontend/dist ./frontend/dist

ENV ENV=production \
    HOST=0.0.0.0 \
    DATA_DIR=/data

RUN mkdir -p /data/uploads /data/exports

EXPOSE 8000

CMD ["sh", "-c", "uvicorn app:app --host 0.0.0.0 --port ${PORT:-8000}"]
