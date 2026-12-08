# Text-to-MQL API image (build with: podman build -t texttomql -f Containerfile .)
FROM docker.io/library/python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

# Install uv and the locked dependencies first so this layer is cached
COPY --from=ghcr.io/astral-sh/uv:0.13.5 /uv /bin/uv
COPY pyproject.toml uv.lock .python-version ./
ENV UV_PYTHON_DOWNLOADS=never
RUN uv sync --frozen --no-dev
ENV PATH="/app/.venv/bin:$PATH"

# Application code (see .containerignore for what is left out)
COPY . .

# Non-root user; the virtualenv and logs directory must be owned by it
RUN useradd --create-home --shell /bin/bash app && \
    mkdir -p /app/logs && \
    chown -R app:app /app/.venv /app/logs
USER app

EXPOSE 8000

# No HEALTHCHECK here: Podman builds OCI images, which do not store it.
# The health check lives in compose.yaml.
CMD ["python", "api_server.py", "--host", "0.0.0.0", "--port", "8000"]
