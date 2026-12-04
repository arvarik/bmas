# ─────────────────────────────────────────────────────────────────────
# LiteLLM — Model Router Container
# ─────────────────────────────────────────────────────────────────────
# Extends the pinned LiteLLM image with the bMAS config generator.
# At startup, entrypoint.sh generates a LiteLLM-native config.yaml
# from bmas.yaml, then launches the proxy.
# ─────────────────────────────────────────────────────────────────────

FROM ghcr.io/berriai/litellm:v1.112.1@sha256:2a7674629d3fe9307c7906a2d72488de6a875e27228fbe0332756753ec4d24b2

# Upstream runs as nonroot (65532) and Chainguard/apko pins =version in /etc/apk/world;
# Wolfi package names encode ABI, so unpinning lets same-ABI security patches apply.
USER root
RUN sed -i 's/=.*//' /etc/apk/world && apk upgrade --no-cache

# Copy config generator and entrypoint
COPY --chown=nonroot:root generate_config.py /app/generate_config.py
COPY --chown=nonroot:root entrypoint.sh /app/entrypoint.sh

USER nonroot

ENTRYPOINT ["/bin/sh", "/app/entrypoint.sh"]
