#!/usr/bin/env bash
set -euo pipefail

# The python-version input predates the decision that callers set up their own Python with actions/setup-python.
# It is kept so existing workflows still run, and it will be removed in v2. Its default is empty, so any value
# means the caller set it.

PYTHON_VERSION="${INPUT_PYTHON_VERSION:-}"

# Workflow commands end at a newline and treat % as an escape, so the caller-supplied value is escaped the way
# the runner expects instead of being allowed to start a command of its own.
escape_workflow_command_data() {
  local data="$1"
  data="${data//'%'/'%25'}"
  data="${data//$'\r'/'%0D'}"
  data="${data//$'\n'/'%0A'}"
  printf '%s' "${data}"
}

if [[ -n "${PYTHON_VERSION}" ]]; then
  echo "::warning::The python-version input is deprecated, does nothing, and will be removed in v2: this action does \
not install or select a Python. Set up the version you want with actions/setup-python before this action, and remove \
python-version from your workflow (it was set to '$(escape_workflow_command_data "${PYTHON_VERSION}")')."
fi
