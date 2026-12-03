# Changelog

All notable changes to Stigmergic (`bmas`) are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- Upgraded `wasmtime` from `48.0.0` to `51.0.0` across `daemon/` and `toolchain-pins.yaml`, and updated conformance scorer `.wat` fixtures to Wasmtime 51 strict component index syntax.
- Standardized Mission Control and CI on Node.js `26` and npm `11` (`.nvmrc`, `toolchain-pins.yaml`, `mission-control/package.json` `engines.node`, `scripts/setup-dev.sh`, and documentation) and migrated `mission-control/Dockerfile` from `node:22-alpine3.23` to `node:26-trixie-slim` with a Node `fetch` healthcheck.
- Upgraded Mission Control major dependencies (`@xyflow/react` `13.0.3`, `vitest` `5.1.2`, `typescript` `7.0.2`, `js-yaml` `5.5.0`, `@playwright/test` `1.65.2` / Chromium `1255`, `@types/node` `26.6.11`) and migrated Mission Control linting from ESLint to `oxlint` (`1.96.0`).

### Added

- Shared Foundation runtime contracts: immutable run admissions, append-only
  runtime journal with unit-of-work crash atomicity, fenced run contexts,
  canonical `bmas-digest` profiles, Ed25519 signed activation grants and model
  effect receipts, and recovery tooling.
- Test-only native Classic runtime pair (`classic/2`) with a schema-driven
  specification editor, atomic cleaner condensation, session isolation,
  persisted actor memory, and strict native resource budgets.
- Patchboard and Stigmergic workspace runtimes sharing the unified Foundation
  admission and capability negotiation contracts.
- End-to-end benchmarking and evaluation platform: immutable dataset versions,
  fenced benchmark attempt scheduling, isolated Wasmtime sandboxed scorer
  execution, judge calibration ledgers, vectorized frozen statistical analysis,
  replay bundles, and regression gates.
- Authoritative `test-manifest.yaml` and `toolchain-pins.yaml` with full-stack
  integration orchestration (`scripts/test-stack.py`) and source-naming checks.
- Community and security governance files: `SECURITY.md`, `CONTRIBUTING.md`,
  `CHANGELOG.md`, issue forms, and pull request template.
- Automated CodeQL, OpenSSF Scorecard, `zizmor`, `actionlint`, Dependabot,
  Grype local container scanning, and `v*.*.*` GitHub Release workflows.

### Security

- Resolved Mission Control npm advisories (updating Next.js to `16.5.0` and
  catching up React `19.3.1` and runtime/UI minor/patch packages with zero
  reported `npm audit` vulnerabilities).
- Locked Python dependencies for `daemon/` and `agent/` with `uv.lock` (with
  `wasmtime` pinned per `toolchain-pins.yaml`).
- Pinned all four Dockerfiles (`daemon`, `agent`, `mission-control`, `litellm`)
  to multi-arch SHA-256 base image digests with build-time OS security
  upgrades and non-root execution in `agent/` and `mission-control/`.
- Pinned all GitHub Actions workflows to 40-character commit SHAs with
  least-privilege `contents: read` permissions and `persist-credentials: false`.
- Hardened request validation, path containment, error sanitization, credential
  redaction, and lockfile-pinned dev setup across Mission Control, the daemon,
  the execution agent, and the test-stack controller (`scripts/test-stack.py`,
  `scripts/setup-dev.sh`).

## [0.2.0] - 2026-06-29

### Changed

- Defaulted the complexity triage classifier to Gemini Flash Lite via LiteLLM
  so starter deployments require no local GPU.
- Kept the local vLLM (`Qwen/Qwen3-1.7B`) triage backend available as an
  optional GPU profile via `triage.backend: local`.

### Added

- Configuration validation tests covering cloud and local triage backends.

## [0.1.0] - 2026-06-16

### Added

- Initial public release of Stigmergic (`bmas`) with the Classic blackboard
  runtime, FastAPI daemon, starter execution agent, LiteLLM model gateway,
  Redis live projections, and Mission Control Next.js dashboard.

[unreleased]: https://github.com/arvarik/bmas/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/arvarik/bmas/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/arvarik/bmas/releases/tag/v0.1.0
