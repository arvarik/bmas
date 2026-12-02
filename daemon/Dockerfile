# bMAS Daemon — Python FastAPI Application
FROM python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.12@sha256:9a080616fc96583cc7014041433121eec66b0e00d255a25b4d9ba81397716fbb /uv /usr/local/bin/uv

ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_COMPILE_BYTECODE=0

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

FROM python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS runtime

RUN apt-get update && apt-get upgrade -y --no-install-recommends && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install the locked virtualenv outside /app so dev volume mounts never shadow it.
COPY --from=builder /opt/venv /opt/venv

COPY src/ src/
COPY tests/ tests/

# Source package is the Python path; suppress .pyc generation so stale
# cache files never shadow updated source when using volume mounts.
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH=/app/src \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

EXPOSE 9000

# Health check — verifies the /health endpoint returns status=healthy
# (not just HTTP 200, which also covers "degraded" states)
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python3 -c "\
import urllib.request, json, sys; \
r = urllib.request.urlopen('http://localhost:9000/health'); \
d = json.loads(r.read()); \
sys.exit(0 if d.get('status') == 'healthy' else 1)"

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "9000", "--workers", "1"]
