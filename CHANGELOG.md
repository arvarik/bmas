# Changelog

All notable changes to Stigmergic (`bmas`) are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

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
- Locked Python dependencies for `daemon/` and `agent/` with `uv.lock` (keeping
  `wasmtime` pinned to `48.x` per `toolchain-pins.yaml`).
- Pinned all four Dockerfiles (`daemon`, `agent`, `mission-control`, `litellm`)
  to multi-arch SHA-256 base image digests with build-time OS security
  upgrades and non-root execution in `agent/` and `mission-control/`.
- Pinned all GitHub Actions workflows to 40-character commit SHAs with
  least-privilege `contents: read` permissions and `persist-credentials: false`.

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
