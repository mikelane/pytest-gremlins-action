#!/usr/bin/env bash
set -euo pipefail

# Used when skip-install is true: the caller's environment provides pytest-gremlins, so check it is new enough.
# The version is read through the same command prefix the tests run under (uv run, poetry run, ...), because
# that environment, not the runner's own Python, is the one that executes pytest. With no prefix, the `python`
# on PATH must be the interpreter that runs pytest.

SCRIPT_DIR="$(dirname "${BASH_SOURCE[0]}")"
# shellcheck source=scripts/pytest-gremlins-requirement.sh
source "${SCRIPT_DIR}/pytest-gremlins-requirement.sh"
# shellcheck source=scripts/escape-workflow-command-data.sh
source "${SCRIPT_DIR}/escape-workflow-command-data.sh"

COMMAND_PREFIX="${INPUT_COMMAND_PREFIX:-}"
PREFIX=()
if [[ -n "${COMMAND_PREFIX}" ]]; then
  read -ra PREFIX <<< "${COMMAND_PREFIX}"
fi

OUTPUT_FILE="$(mktemp)"
trap 'rm -f "${OUTPUT_FILE}"' EXIT

# The output is streamed to the log and kept, so a status can be explained when the checker did not explain it.
set +e
{
  "${PREFIX[@]+"${PREFIX[@]}"}" python "${SCRIPT_DIR}/compare_installed_version.py" \
    pytest-gremlins "${PYTEST_GREMLINS_MINIMUM}" "${PYTEST_GREMLINS_NEXT_MAJOR}" "${COMMAND_PREFIX}"
} 2>&1 | tee "${OUTPUT_FILE}"
STATUS="${PIPESTATUS[0]}"
set -e

# The checker prints an ::error:: line on every non-zero exit, so a failing status with none means the command
# prefix itself failed. That includes 1 and 2, which the checker also uses, and anything above 2, such as 127
# when the tool or python is missing.
if (( STATUS != 0 )) && ! grep -q '^::error::' "${OUTPUT_FILE}"; then
  if [[ -n "${COMMAND_PREFIX}" ]]; then
    MESSAGE="the command-prefix '$(escape_workflow_command_data "${COMMAND_PREFIX}")' followed by python exited \
with status ${STATUS} before the check ran. Make sure that command exists in the environment this action runs in."
  else
    MESSAGE="python exited with status ${STATUS} (is python on PATH?) before the check ran."
  fi
  echo "::error::Could not check the installed pytest-gremlins version: ${MESSAGE}"
fi
exit "${STATUS}"
