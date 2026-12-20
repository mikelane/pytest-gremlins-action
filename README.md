# pytest-gremlins-action

Drop [pytest-gremlins](https://github.com/mikelane/pytest-gremlins) mutation testing into your CI pipeline in one step.

## Demo

[![pytest-gremlins-action demo: parallel mutation testing + score gate in one line of YAML](https://img.youtube.com/vi/ogRcq9HDTRs/maxresdefault.jpg)](https://youtu.be/ogRcq9HDTRs)

## Features

- Run mutation testing in CI with one step
- Incremental caching across workflow runs (13x speedup on repeat runs)
- Score ratcheting — mutation score can only go up
- PR comments with mutation report and surviving mutations table
- Shields.io badge for README embedding

## Quick Start

```yaml
- uses: mikelane/pytest-gremlins-action@v1
```

## Full Example

```yaml
name: Mutation Testing
on: [pull_request]

jobs:
  mutants:
    runs-on: ubuntu-latest
    permissions:
      contents: write
      pull-requests: write

    steps:
      - uses: actions/checkout@v6

      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Install dependencies
        run: pip install -e ".[dev]"

      - uses: mikelane/pytest-gremlins-action@v1
        id: gremlins
        with:
          cache: 'true'
          parallel: 'true'

      - name: Show score
        run: echo "Mutation score: ${{ steps.gremlins.outputs.score }}%"
```

## Inputs

| Input | Default | Description |
|-------|---------|-------------|
| `python-version` | `''` | **Deprecated, does nothing, and will be removed in v2.** The action never installs a Python; set one up with `actions/setup-python`. Setting it to any value logs a warning |
| `parallel` | `'true'` | Enable parallel mutation testing |
| `workers` | `''` | Worker count (empty = all cores) |
| `cache` | `'true'` | Enable incremental cache |
| `targets` | `''` | Source paths to mutate |
| `extra-args` | `''` | Additional pytest arguments |
| `ratchet-file` | `'.gremlins-score'` | Score threshold file |
| `command-prefix` | `''` | Command prefix for pytest, such as `uv run` or `poetry run`. With no prefix, `python` on `PATH` must be the interpreter that runs pytest (it is the one `skip-install` checks) |
| `skip-install` | `'false'` | Skip installing pytest-gremlins because your environment provides it. The run fails if the installed version is older than the minimum below. With no `command-prefix`, the `python` on `PATH` must be the interpreter that runs pytest |
| `pr-comment` | `'true'` | Post PR comment |

## Caching

With `cache: 'true'` (the default) the action restores `.gremlins_cache/` before the run and saves it after,
even when the score check fails. The key hashes your source files, test files and `pyproject.toml`, and a
changed file still starts from the most recently saved cache, because the `gremlins-` restore-keys prefix matches
any earlier key.

Releases before v1.2.1 cached `.gremlin-cache.db`, a file pytest-gremlins never writes, so the cache was never
warmed and every run started cold. The first run after upgrading rebuilds the cache once. The action also now
installs `pytest-gremlins>=1.14.0,<2`, so a future 2.0 release cannot reach `@v1` users unannounced.

## Supported pytest-gremlins versions

The action supports `pytest-gremlins>=1.14.0,<2`. 1.14.0 is the first release that supports every documented path:
1.5.1 was the first to write the JSON report and every field the action requires, but only 1.14.0 writes a report
for a run with zero gremlins, which the action needs to pass without a score instead of failing on a missing report. By default the action installs that range. With
`skip-install: 'true'` it checks the pytest-gremlins that `command-prefix` runs and fails, naming the installed and
required versions, when it is older than 1.14.0 or missing. A version at or above 2 logs a warning that the action is untested with that major version and the run continues. A passing check prints the version it found.

## Outputs

| Output | Description |
|--------|-------------|
| `score` | Mutation score (%) |
| `zapped` | Killed mutations |
| `survived` | Surviving mutations |
| `timeout` | Timed-out mutations |
| `error` | Mutations that errored and were not evaluated |
| `total` | Total mutations |
| `pardoned` | Pardoned mutations |
| `passed` | `'true'` if score >= threshold, or if no gremlins were eligible (no score) |
| `badge-url` | Shields.io badge URL |

## Failure modes

The action never reports a score it could not compute. A run fails, with an `::error::` that names the likely
causes (pytest-gremlins older than 1.14.0, `--gremlin-report` without `json`, a crash, or a baseline that was not
green), and leaves the ratchet file untouched when:

- `coverage/gremlins/gremlins.json` is missing or empty.
- The report is not valid JSON, or its `summary` is missing or has a missing or non-numeric field.
- No gremlin reached a verdict: after subtracting pardoned gremlins, some remain and
  `zapped + survived + timeout` is 0 (`no gremlin reached a verdict: N errored`).
- The report's `summary.evaluation_status` (pytest-gremlins#1194) is `failed`, is a value this action does not know,
  or contradicts the counts. `no_eligible_gremlins` passes without a score only when `total - pardoned` is 0.
  `partial` and `complete` are scored only when at least one gremlin is eligible and at least one reached a verdict.
  Reports without the field are judged from the counts.

A report with nothing eligible (`total - pardoned` is 0) passes, but it has no score: the `score` output is not set,
the ratchet file is not touched and no badge is generated. The ratchet only rises on a run whose report exists and has
at least one verdict.

The ratchet only moves on a branch push. On a detached checkout, such as a `pull_request` run, a higher score passes
with a `::notice::` and `.gremlins-score` is neither written, committed nor pushed.

The PR comment lists the number of errored gremlins and adds a note when it is above 0. Errored gremlins produced no
verdict and count against the score as not zapped.

## Badge

Add to your README:

```markdown
![Mutation Score](https://img.shields.io/badge/mutation_score-85.7%25-brightgreen)
```

Or use the `badge-url` output dynamically.

## Prerequisites

This action requires `jq` on the runner. GitHub-hosted runners (`ubuntu-latest`,
`macos-latest`, `windows-latest`) include `jq` by default. If you use a self-hosted
runner, install `jq` before calling this action.

## Permissions

| Permission | Why |
|-----------|-----|
| `contents: write` | Auto-commit ratchet score updates |
| `pull-requests: write` | Post PR comments |

## License

MIT
