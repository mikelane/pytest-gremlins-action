#!/usr/bin/env bash
set -euo pipefail

# shellcheck source=scripts/pytest-gremlins-requirement.sh
source "$(dirname "${BASH_SOURCE[0]}")/pytest-gremlins-requirement.sh"

REQUIREMENT="pytest-gremlins>=${PYTEST_GREMLINS_MINIMUM},<${PYTEST_GREMLINS_NEXT_MAJOR}"

if ! pip install "${REQUIREMENT}"; then
  echo "::error::pip could not install ${REQUIREMENT}. Check the pip output above, or set skip-install to true \
and provide pytest-gremlins in your own environment."
  exit 1
fi
