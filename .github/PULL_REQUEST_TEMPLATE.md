## What changes and why

<!-- Summarize the behavior change and motivation in one or two plain sentences. -->

## Verification

<!-- List the exact test-manifest groups or component commands you ran and their results. -->

- `python3 scripts/run-test-manifest.py --group ...`
- `./scripts/bmas docs-check`

## Checklist

- [ ] Targets `main` and keeps the diff focused on one cohesive change
- [ ] New or updated behavior is covered by tests (without weakening existing assertions)
- [ ] Affected documentation under `docs/` and `CHANGELOG.md` (`[Unreleased]`) is updated if needed
- [ ] Source identifiers and filenames pass `python3 scripts/check-source-naming.py`
- [ ] Local Markdown links pass `./scripts/bmas docs-check`
- [ ] Relevant `test-manifest.yaml` checks (or `./scripts/bmas test`) pass
