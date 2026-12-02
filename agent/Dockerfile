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

COPY api_server.py .
COPY bmas_protocol/ ./bmas_protocol/

RUN addgroup --system --gid 1001 bmas \
    && adduser --system --uid 1001 --ingroup bmas bmas \
    && mkdir -p /var/lib/bmas-agent/traces /var/lib/bmas-agent/activations \
    && chown -R bmas:bmas /var/lib/bmas-agent

USER bmas

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TRACE_SPOOL_DIR=/var/lib/bmas-agent/traces \
    ACTIVATION_CACHE_DIR=/var/lib/bmas-agent/activations

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --retries=5 \
  CMD python3 -c "import json,urllib.request,sys; data=json.loads(urllib.request.urlopen('http://127.0.0.1:8000/health').read()); sys.exit(0 if data.get('status') == 'healthy' else 1)"

CMD ["uvicorn", "api_server:app", "--host", "0.0.0.0", "--port", "8000"]
