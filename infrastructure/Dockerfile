FROM node:24-slim AS frontend
WORKDIR /web
COPY apps/web/package*.json ./
RUN npm ci
COPY apps/web ./
RUN npm run build

FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY . .
COPY --from=frontend /web/dist /app/apps/web/dist
RUN pip install --no-cache-dir uv && uv sync --locked --no-dev
RUN useradd --create-home procureiq && mkdir -p /app/data && chown -R procureiq:procureiq /app
USER procureiq
EXPOSE 8001
CMD ["sh", "-c", ".venv/bin/python -m alembic upgrade head && exec .venv/bin/python -m uvicorn procureiq.main:app --host 0.0.0.0 --port 8001"]
