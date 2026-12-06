FROM python:3.12-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir uv && uv sync --locked --no-dev
RUN useradd --create-home procureiq && mkdir -p /app/data && chown -R procureiq:procureiq /app
USER procureiq
EXPOSE 8001
CMD ["sh", "-c", "uv run alembic upgrade head && uv run uvicorn procureiq.main:app --host 0.0.0.0 --port 8001"]
