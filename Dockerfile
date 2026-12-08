# The hosted app on Fly.io (fly.toml). Fly builds it remotely with `fly deploy`; Docker isn't
# needed on this PC. .dockerignore keeps data/ and every database out of the build.

# 1. Build the frontend.
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# 2. The server: the API and the built frontend on one port, behind a password (app/hosted.py).
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    REEL_RECIPES_FRONTEND_DIST=/app/frontend/dist
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/alembic.ini ./
COPY backend/migrations ./migrations
COPY backend/app ./app
COPY --from=web /web/dist /app/frontend/dist
EXPOSE 8080
# Fly's proxy terminates https and forwards plain http.
CMD ["uvicorn", "app.hosted:app", "--host", "0.0.0.0", "--port", "8080", "--proxy-headers", "--forwarded-allow-ips", "*"]
