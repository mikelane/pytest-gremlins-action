#!/usr/bin/env bash
set -euo pipefail

# Used when skip-install is true: the caller's environment provides pytest-gremlins, so check it is new enough.
# The version is read through the same command prefix the tests run under (uv run, poetry run, ...), because
# that environment, not the runner's own Python, is the one that executes pytest.

# shellcheck source=/dev/null
source "$(dirname "${BASH_SOURCE[0]}")/pytest-gremlins-requirement.env"

PREFIX=()
if [[ -n "${INPUT_COMMAND_PREFIX:-}" ]]; then
  read -ra PREFIX <<< "${INPUT_COMMAND_PREFIX}"
fi

"${PREFIX[@]+"${PREFIX[@]}"}" python "$(dirname "${BASH_SOURCE[0]}")/check_installed_version.py" \
  pytest-gremlins "${PYTEST_GREMLINS_MINIMUM}"
