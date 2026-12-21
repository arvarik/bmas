# ─────────────────────────────────────────────────────────────────────
# LiteLLM — Model Router Container
# ─────────────────────────────────────────────────────────────────────
# Extends the pinned LiteLLM image with the bMAS config generator.
# At startup, entrypoint.sh generates a LiteLLM-native config.yaml
# from bmas.yaml, then launches the proxy.
# ─────────────────────────────────────────────────────────────────────

FROM ghcr.io/berriai/litellm:1.114.2@sha256:bbd6a42197374609fba9da8ca2e4a48d96cae2c60662d94ecd4627fe3481bec3

# Upstream runs as nonroot (65532) and Chainguard/apko pins =version in /etc/apk/world;
# Wolfi package names encode ABI, so unpinning lets same-ABI security patches apply.
USER root
RUN sed -i 's/=.*//' /etc/apk/world && apk upgrade --no-cache

# Copy config generator and entrypoint
COPY --chown=nonroot:root generate_config.py /app/generate_config.py
COPY --chown=nonroot:root entrypoint.sh /app/entrypoint.sh

USER nonroot

ENTRYPOINT ["/bin/sh", "/app/entrypoint.sh"]
