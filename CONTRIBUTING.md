# Contributing to Stigmergic (bMAS)

Contributions — bug fixes, runtime conformance work, evaluation improvements,
security hardening, and documentation updates — are welcome.

Read [Development](docs/DEVELOPMENT.md) and the
[Documentation Index](docs/README.md) before making substantial changes.

## Prerequisites

`toolchain-pins.yaml` is the authoritative specification for the development and
CI toolchain:

- **Python 3.13** (with [uv](https://docs.astral.sh/uv/) `0.13.x` recommended
  for lockfile management)
- **Node.js 26** and **npm** (`11`)
- **Redis** (`7` or `8`) for stack-backed tests and live projections
- **Docker 24+** and **Docker Compose 2.20+** for full container builds
- **`curl`** for starter and health scripts

## Local Setup

Set up the local `.venv` and `mission-control` dependencies from the repository
root:

```bash
./scripts/bmas setup-dev
```

If you manage component virtual environments directly with `uv`:

```bash
uv sync --project daemon --locked
uv sync --project agent --locked
```

For Mission Control only:

```bash
cd mission-control
npm ci
npx playwright install chromium
```

## Repository Structure

| Path | Purpose |
| :--- | :--- |
| `daemon/` | FastAPI orchestration service, runtime journal, Classic/Patchboard/Stigmergic engines, and benchmark/evaluation subsystems |
| `agent/` | Starter execution API, `bmas_protocol` signing/digest profile, and Hermes node adapter |
| `mission-control/` | Next.js operator dashboard, server proxy routes, Vitest suite, and Playwright suites |
| `litellm/` | LiteLLM proxy container and `bmas.yaml` config generator |
| `redis/` | Redis configuration template and entrypoint |
| `conformance/` | Authority map, runtime/proposal fixtures, and isolated reference scorer |
| `eval/` | Legacy evaluation CLI facade and tests |
| `scripts/` | `bmas` CLI, test-stack controller, manifest runner, schema generators, and repo checks |
| `schemas/` | JSON schemas for `test-manifest.yaml` and result records |
| `test-manifest.yaml` | Authoritative list of required checks and CI partition profiles |

## Verification and Quality Gates

Every pull request must satisfy the authoritative check set in
`test-manifest.yaml`. Run the complete suite locally before opening a PR:

```bash
./scripts/bmas test
```

You can also run targeted manifest groups or component checks:

```bash
python3 scripts/run-test-manifest.py --group daemon.lint
python3 scripts/run-test-manifest.py --group daemon.typecheck
python3 scripts/run-test-manifest.py --group daemon.tests
python3 scripts/run-test-manifest.py --group agent.tests
python3 scripts/run-test-manifest.py --group evaluation.tests
python3 scripts/run-test-manifest.py --group mission-control.tests
```

### Repository Invariants

- **Test manifest parity**: `scripts/validate-test-manifest.py` verifies that
  `.github/workflows/ci.yml` partitions (`ci.daemon-core`, `ci.daemon-runtime`,
  `ci.daemon-stack`, `ci.agent`, `ci.evaluation`, `ci.mission-control`) cover
  the exact same `active_required` groups as the local `complete` profile.
- **Version-free source naming**: `scripts/check-source-naming.py` rejects new
  version tokens (`v1`, `v2`) and numeric version suffixes in source
  identifiers, comments, YAML/JSON keys, and filenames. Store contract versions
  only in explicit metadata values.
- **Configuration and schema sync**: Changes to `daemon/src/config_schema.py`
  must update affected examples, regenerate
  `docs/reference/config.schema.json` (`python3 scripts/generate_config_schema.py`),
  and pass `python3 scripts/validate_configs.py`.
- **Documentation links**: `./scripts/bmas docs-check` (`scripts/validate_docs.py`)
  checks every local link across all tracked Markdown files.
- **Container & workflow hygiene**: Local Dockerfiles pin multi-arch SHA-256
  base digests and pass Grype container scans in CI; workflows pass `zizmor`,
  `actionlint`, and CodeQL.

## Pull Request Process

1. Branch from `main` and keep each pull request focused on one cohesive change.
2. Add or update tests covering the change — never weaken existing assertions or
   conformance fixtures to make a test pass.
3. Update relevant documentation under `docs/` and add a concise user-facing
   entry under `[Unreleased]` in `CHANGELOG.md` when behavior changes.
4. Confirm `./scripts/bmas docs-check` and the relevant test-manifest groups (or
   `./scripts/bmas test`) pass locally.
5. Open the pull request using the repository template and wait for all required
   checks (`Daemon — core & contracts`, `Daemon — runtime & invariants`,
   `Daemon — conformance & stack`, `Agent — tests`,
   `Evaluation harness — tests`, `Mission Control — lint + type-check + build`,
   Docker scans, workflow lint, and CodeQL) to turn green.

## Reporting Security Problems

Do not open a public issue for security reports. Follow [SECURITY.md](SECURITY.md).

## License

Stigmergic (`bmas`) is licensed under the [GNU Affero General Public License v3.0](LICENSE).
Contributions are submitted under the same license.
