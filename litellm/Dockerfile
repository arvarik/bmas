# ─────────────────────────────────────────────────────────────────────
# LiteLLM — Model Router Container
# ─────────────────────────────────────────────────────────────────────
# Extends the pinned LiteLLM image with the bMAS config generator.
# At startup, entrypoint.sh generates a LiteLLM-native config.yaml
# from bmas.yaml, then launches the proxy.
# ─────────────────────────────────────────────────────────────────────

FROM ghcr.io/berriai/litellm:v1.108.23@sha256:d770eb46b377f417c8de10b8ae33c82a86fe193fa639f3b7010588f4c37d068b

RUN apk upgrade --no-cache

# Copy config generator and entrypoint
COPY generate_config.py /app/generate_config.py
COPY entrypoint.sh /app/entrypoint.sh

ENTRYPOINT ["/bin/sh", "/app/entrypoint.sh"]
