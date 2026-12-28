# ─────────────────────────────────────────────────────────────────────
# LiteLLM — Model Router Container
# ─────────────────────────────────────────────────────────────────────
# Extends the pinned LiteLLM image with the bMAS config generator.
# At startup, entrypoint.sh generates a LiteLLM-native config.yaml
# from bmas.yaml, then launches the proxy.
# ─────────────────────────────────────────────────────────────────────

FROM ghcr.io/berriai/litellm:1.115.1@sha256:77a5829661ef3bcf03ba661ce9e59668ceaab6e1d1dc6dc52b14811209c43110

# Upstream runs as nonroot (65532) and Chainguard/apko pins =version in /etc/apk/world;
# Wolfi package names encode ABI, so unpinning lets same-ABI security patches apply.
USER root
RUN sed -i 's/=.*//' /etc/apk/world && apk upgrade --no-cache

# Copy config generator and entrypoint
COPY --chown=nonroot:root generate_config.py /app/generate_config.py
COPY --chown=nonroot:root entrypoint.sh /app/entrypoint.sh

USER nonroot

ENTRYPOINT ["/bin/sh", "/app/entrypoint.sh"]
