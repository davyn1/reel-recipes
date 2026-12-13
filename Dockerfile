# One image for both Fly apps: your private app (fly.toml) and the public demo (fly.demo.toml).
# Fly builds it remotely; CI checks that it builds. .dockerignore keeps data/ and every database
# out of the build: the only recipes inside are the made-up demo ones.

# 1. Build the frontend.
FROM node:22-slim AS web
# "true" for the public demo: the app then says it's a demo of invented recipes.
ARG VITE_DEMO=""
ENV VITE_DEMO=$VITE_DEMO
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
COPY demo/demo_export.json /app/demo/demo_export.json
COPY --from=web /web/dist /app/frontend/dist
EXPOSE 8080
# Fly's proxy terminates https and forwards plain http.
CMD ["uvicorn", "app.hosted:app", "--host", "0.0.0.0", "--port", "8080", "--proxy-headers", "--forwarded-allow-ips", "*"]
