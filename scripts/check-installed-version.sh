#!/usr/bin/env bash
set -euo pipefail

# Used when skip-install is true: the caller's environment provides pytest-gremlins, so check it is new enough.
# The version is read through the same command prefix the tests run under (uv run, poetry run, ...), because
# that environment, not the runner's own Python, is the one that executes pytest. With no prefix, the `python`
# on PATH must be the interpreter that runs pytest.

SCRIPT_DIR="$(dirname "${BASH_SOURCE[0]}")"
# shellcheck source=scripts/pytest-gremlins-requirement.sh
source "${SCRIPT_DIR}/pytest-gremlins-requirement.sh"

COMMAND_PREFIX="${INPUT_COMMAND_PREFIX:-}"
PREFIX=()
if [[ -n "${COMMAND_PREFIX}" ]]; then
  read -ra PREFIX <<< "${COMMAND_PREFIX}"
fi

STATUS=0
"${PREFIX[@]+"${PREFIX[@]}"}" python "${SCRIPT_DIR}/compare_installed_version.py" \
  pytest-gremlins "${PYTEST_GREMLINS_MINIMUM}" "${PYTEST_GREMLINS_NEXT_MAJOR}" "${COMMAND_PREFIX}" || STATUS=$?

# 0 means supported, 1 means unsupported and 2 means the checker already explained why it could not compare.
# Anything else means the command did not run the checker at all (127 when the tool or python is missing).
if (( STATUS > 2 )); then
  echo "::error::Could not check the installed pytest-gremlins version: the command-prefix '${COMMAND_PREFIX}' \
followed by python exited with status ${STATUS} before the check ran. Make sure that command exists in the \
environment this action runs in."
fi
exit "${STATUS}"
