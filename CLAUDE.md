# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

GitHub Actions composite action that wraps [pytest-gremlins](https://github.com/mikelane/pytest-gremlins) mutation testing for CI pipelines. Installs pytest-gremlins, runs mutation testing, parses results, ratchets scores, posts PR comments, and generates badges.

## Repository Layout

- `action.yml` — composite action definition (inputs, outputs, step orchestration)
- `scripts/` — bash scripts called from action.yml steps
- `.github/workflows/ci.yml` — validates YAML and runs shellcheck on scripts
- `.github/workflows/integration-test.yml` — end-to-end test against a fixture project
- `docs/spikes/` — spike decision docs (never merged to main)
- `docs/plans/` — implementation plans

## How the Action Works

1. Restore `.gremlins_cache/` via `actions/cache/restore` (pinned to a commit SHA, `# v4.3.0`) (if `cache: 'true'`)
2. `pip install "pytest-gremlins>=1.14.0,<2"` via `scripts/install-pytest-gremlins.sh` (skipped when `skip-install: 'true'`, which instead fails if the pytest-gremlins in the `command-prefix` environment is older than the minimum). The range lives only in `scripts/pytest-gremlins-requirement.sh`. `features/report_contract_releases.json` maps each report field and behavior the scripts rely on to the first pytest-gremlins release that provides it, and the scenarios require the minimum to equal the newest release among the required entries
3. Run `pytest --gremlins --gremlin-report=json` with flags built from inputs
4. Parse `gremlin-report.json` with `jq` → set GitHub outputs
5. Ratchet: compare score against `.gremlins-score`, fail if decreased, auto-commit if improved
6. Post/update PR comment with mutation report (deduplicated via HTML marker)
7. Generate shields.io badge URL
8. Save `.gremlins_cache/` via `actions/cache/save` (pinned to a commit SHA, `# v4.3.0`) (if `cache: 'true'`, `if: always()`), so the cache is kept even when the score gate fails. The save reuses the restore step's `cache-primary-key` output.

## pytest-gremlins Key Facts

- `--gremlins` activates mutation testing (without it, pytest runs normally)
- Parallelism: `--gremlin-parallel` / `--gremlin-workers=N` — uses ProcessPoolExecutor, NOT xdist
- Cache: `--gremlin-cache` — SQLite at `.gremlins_cache/results.db` (inside the `.gremlins_cache/` directory), keyed by content hash
- Score = (zapped + timeout) / (total - pardoned) * 100
- JSON report: `--gremlin-report=json` writes to `coverage/gremlins/gremlins.json` (first written in 1.5.1; the action requires >= 1.14.0, the first release that also writes it for a zero-gremlin run)
- JSON report schema: `summary.{percentage, zapped, survived, timeout, total, pardoned}`
- Config in `pyproject.toml` under `[tool.pytest-gremlins]` — the action reads from there automatically

## Development

- Validate YAML: `python3 -c "import yaml; yaml.safe_load(open('action.yml'))"`
- Check scripts: `shellcheck scripts/*.sh`
- Test locally: push a branch — CI and integration-test workflows validate everything
- Every `uses:` in `action.yml` is pinned to a full 40-character commit SHA with a `# vX.Y.Z` comment (a test enforces it); Dependabot's `github-actions` ecosystem bumps them
- Commit style: Conventional Commits (`type(scope): summary`)

## Architecture

Composite action (not Docker, not JavaScript). External bash scripts in `scripts/` for testability and maintainability. PR comments via GitHub REST API with `curl`. Cache via split `actions/cache/restore` (pinned to a commit SHA, `# v4.3.0`) (early) and `actions/cache/save` (pinned to a commit SHA, `# v4.3.0`) (last, `if: always()`). Ratchet auto-commits via `GITHUB_TOKEN`.
