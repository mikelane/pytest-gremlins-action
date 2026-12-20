#!/usr/bin/env bash
set -euo pipefail

# The python-version input predates the decision that callers set up their own Python with actions/setup-python.
# It is kept so existing workflows still run. Only a caller who sets a value other than the default is warned.
DEFAULT_PYTHON_VERSION="3.12"

PYTHON_VERSION="${INPUT_PYTHON_VERSION:-}"

if [[ -n "${PYTHON_VERSION}" && "${PYTHON_VERSION}" != "${DEFAULT_PYTHON_VERSION}" ]]; then
  # Workflow commands end at a newline, so the caller-supplied value is cut at its first line.
  echo "::warning::The python-version input is deprecated and does nothing: this action does not install or select a Python. \
Set up the version you want with actions/setup-python before this action, and remove python-version from your workflow \
(it was set to '${PYTHON_VERSION%%$'\n'*}')."
fi
