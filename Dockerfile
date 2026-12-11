FROM python:3.13-slim

LABEL org.opencontainers.image.title="penguins-etl" \
      org.opencontainers.image.description="Containerized ETL pipeline that summarizes the Palmer Penguins dataset by species and island." \
      org.opencontainers.image.source="https://github.com/Katya1333/Palmer-Penguins-ETL-Pipeline"

COPY --from=ghcr.io/astral-sh/uv:0.12.18 /uv /bin/uv

RUN useradd --create-home app \
    && mkdir -p /app/output \
    && chown -R app:app /app

WORKDIR /app

COPY pyproject.toml uv.lock ./

# No --no-dev: pytest must be in the image so the test command works
RUN uv sync --frozen --no-install-project --no-cache

COPY src/ ./src/
COPY data/ ./data/
COPY tests/ ./tests/

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH=/app/src \
    PYTHONUNBUFFERED=1

USER app

CMD ["python", "-m", "penguins_etl.main"]
