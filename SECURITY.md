# Security Policy

Stigmergic (`bmas`) coordinates LLM-backed agents across a FastAPI daemon,
execution agents, LiteLLM, Redis, and Mission Control. It handles provider
keys, internal service credentials, user uploads, and SQLite task history, so
security reports receive top priority.

## Supported Versions

Security fixes land on `main` and the latest release. Upgrade to the latest
code before reporting an issue and note whether the behavior persists.

| Version | Supported |
| ------- | --------- |
| `main` / latest release | Yes |
| Older releases | No |

## Reporting a Vulnerability

Do not disclose security vulnerabilities in a public GitHub issue, discussion,
or pull request. Report them privately in one of two ways:

- Use **Report a vulnerability** on the
  [Security tab](https://github.com/arvarik/bmas/security/advisories/new)
  (preferred — GitHub keeps the advisory private through triage and release).
- Email the maintainer at
  [arvind.arikatla@gmail.com](mailto:arvind.arikatla@gmail.com) with
  `bMAS security` in the subject line.

Include the following details in your report:

1. The commit SHA or release tag, plus how you run the stack (Docker Compose,
   development Compose, or a local Python/Node environment with external Hermes
   nodes).
2. Relevant non-secret configuration (`bmas.yaml` runtime mode,
   `BMAS_BIND_ADDRESS`, `coordination.admit_test_only_runtimes`,
   `foundation_gates`, and whether a reverse proxy terminates TLS).
3. Minimal reproduction steps and the concrete security impact.

Never include `.env`, `BMAS_API_KEY`, `BMAS_DASHBOARD_KEY`, `BMAS_EXECUTE_KEY`,
`BMAS_NODE_KEY`, `LITELLM_MASTER_KEY`, or model provider API keys in a report.

We aim to acknowledge reports within 72 hours, share a remediation plan within
7 days, coordinate disclosure with a fix release, and credit reporters in the
advisory unless anonymity is requested.

Hardening suggestions without an exploitable vulnerability can be opened in a
public [GitHub issue](https://github.com/arvarik/bmas/issues/new/choose).

## Security Model and Trust Boundaries

- **Loopback binding by default**: `docker-compose.yml` binds published service
  ports to `127.0.0.1` (`BMAS_BIND_ADDRESS`). Exposing Mission Control or the
  daemon outside localhost requires a firewall and TLS termination at a reverse
  proxy (see [Deployment](docs/DEPLOYMENT.md)).
- **Separated service credentials**: `./scripts/bmas init` generates distinct
  credentials in `.env` (`0600`) for each boundary:
  - `BMAS_DASHBOARD_KEY`: browser HTTP Basic access to Mission Control.
  - `BMAS_API_KEY`: Mission Control server routes and approved API clients
    calling daemon mutation endpoints.
  - `BMAS_EXECUTE_KEY`: daemon and Mission Control calling execution-agent
    `/execute`, cancellation, and Hermes proxy endpoints.
  - `BMAS_NODE_KEY`: execution agents submitting logs, traces, and artifacts to
    the daemon ingest API.
  - `LITELLM_MASTER_KEY`: daemon and starter agent authenticating to LiteLLM.
  Mission Control keeps daemon, agent, and Redis credentials in server routes
  and never exposes them to browser JavaScript.
- **Signed activation grants and receipts**: Foundation runtime activations and
  model effect receipts are signed and verified using Ed25519 keys across the
  daemon and `agent/bmas_protocol/`.
- **Sandboxed evaluation scorers**: Sandboxed scorers execute inside Wasmtime
  (`conformance/reference_scorer/`) with isolated byte-level boundaries and
  explicit resource limits.
- **Hermes execution nodes**: Enabling `BMAS_EXECUTION_BACKEND=hermes` grants
  execution nodes tool access (such as shell and file tools). Run Hermes nodes
  as dedicated unprivileged service accounts over private networks or tunnels
  with minimal profile toolsets (see [Node Setup](docs/NODE_SETUP.md)).

## Scope

In scope: `daemon/`, `agent/`, `mission-control/`, `litellm/`, `redis/`,
`conformance/`, `scripts/`, and the container builds defined in this
repository.

Out of scope:

- Deployments exposed to shared or public networks without TLS, firewall
  controls, or distinct service keys.
- Vulnerabilities in third-party LLM providers, LiteLLM upstream model adapters,
  or external Hermes installations beyond the documented `bmas` boundary.
- Automated scanner findings without reproducible security impact.

## Supply Chain and CI Controls

- GitHub Actions workflows pin actions to 40-character commit SHAs with minimal
  `contents: read` permissions and `persist-credentials: false`, audited by
  `zizmor`, `actionlint`, CodeQL, and OpenSSF Scorecard.
- Container Dockerfiles pin base images by multi-architecture SHA-256 digest,
  apply OS security updates at build time, and are scanned with Grype in CI.
- Python dependencies for `daemon/` and `agent/` use locked `uv.lock`
  manifests; `mission-control/` uses `package-lock.json`, `allowScripts`, and
  `npm audit`.
