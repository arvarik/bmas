# ─────────────────────────────────────────────────────────────────────
# LiteLLM — Model Router Container
# ─────────────────────────────────────────────────────────────────────
# Extends the pinned LiteLLM image with the bMAS config generator.
# At startup, entrypoint.sh generates a LiteLLM-native config.yaml
# from bmas.yaml, then launches the proxy.
# ─────────────────────────────────────────────────────────────────────

FROM ghcr.io/berriai/litellm:1.112.2@sha256:3c608333c550304e7fbfa2bcfc0cb9d6a901bba99d9b797d0ea1e3dcb268ed6f

# Upstream runs as nonroot (65532) and Chainguard/apko pins =version in /etc/apk/world;
# Wolfi package names encode ABI, so unpinning lets same-ABI security patches apply.
USER root
RUN sed -i 's/=.*//' /etc/apk/world && apk upgrade --no-cache

# Copy config generator and entrypoint
COPY --chown=nonroot:root generate_config.py /app/generate_config.py
COPY --chown=nonroot:root entrypoint.sh /app/entrypoint.sh

USER nonroot

ENTRYPOINT ["/bin/sh", "/app/entrypoint.sh"]
