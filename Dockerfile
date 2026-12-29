# Reproducible single-origin React + FastAPI demo for Render free Docker.
FROM node:24-bookworm-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PUBLIC_DEMO=1 PUBLIC_DEMO_COOKIE_SECURE=1 PORT=10000
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt /tmp/requirements.txt
RUN python -m pip install --no-cache-dir -r /tmp/requirements.txt
COPY backend/ ./backend/
COPY datasets/ ./datasets/
COPY --from=web /web/dist ./frontend/dist/
RUN useradd --create-home --uid 10001 demo && chown -R demo:demo /app
USER demo
WORKDIR /app/backend
EXPOSE 10000
CMD ["sh", "-c", "exec python -m uvicorn app.main:app --host 0.0.0.0 --port \"${PORT:-10000}\" --workers 1"]
