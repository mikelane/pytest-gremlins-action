# Contributing to pytest-gremlins-action

Thank you for your interest in contributing! This document explains how to get
involved, from filing issues to landing code.

## Code of Conduct

This project follows the [Contributor Covenant](CODE_OF_CONDUCT.md). By
participating, you agree to uphold it. Report concerns to the maintainers.

## Ways to Contribute

- **Bug reports** — open an issue using the bug report template
- **Feature requests** — open an issue using the feature request template
- **Documentation** — typos, clarifications, examples
- **Code** — fixes, features, tests; follow the workflow below

## Development Setup

This is a GitHub Actions composite action. No local build tooling is required —
the action is pure YAML. To test changes, push a branch and the CI workflow will
validate the action structure.

## Pull Request Workflow

1. **File an issue first** for non-trivial changes — avoids duplicate effort
2. Fork the repo and create a branch: `git checkout -b issue-NNN-short-description`
3. Write tests _before_ code (TDD)
4. Commit using [Conventional Commits](https://www.conventionalcommits.org/)
5. Push and open a PR; fill in the template fully
6. Address review feedback; one approval required to merge

## Commit Style

    type(scope): short imperative summary

    - type: feat | fix | chore | docs | test | refactor | perf | ci
    - scope: optional, e.g. (action), (cache), (parallel)
    - summary: lowercase, no trailing period, <= 72 chars

## Changing the Minimum pytest-gremlins Version

The supported range is written once, in `scripts/pytest-gremlins-requirement.sh`. When the action starts relying
on a new report field or behavior, add it to `features/report_contract_releases.json` with the first release that
provides it; the scenarios fail until the minimum in the requirement file matches the newest required release and
the README and CLAUDE.md cite the same range.

## Release Notes

This repository has no `CHANGELOG.md` and does not need one. Release notes live in
[GitHub Releases](https://github.com/mikelane/pytest-gremlins-action/releases) only: write them in the release
that publishes the tag, and put anything a user must act on (a changed default, a new minimum
pytest-gremlins version, a deprecated input) at the top.

## Reporting Security Issues

**Do not open a public issue for security vulnerabilities.** See [SECURITY.md](SECURITY.md).

## Questions?

Open a [Discussion](https://github.com/mikelane/pytest-gremlins-action/discussions) — issues are
for confirmed bugs and accepted feature requests.
