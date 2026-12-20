#!/usr/bin/env bash
set -euo pipefail

# shellcheck source=scripts/pytest-gremlins-requirement.sh
source "$(dirname "${BASH_SOURCE[0]}")/pytest-gremlins-requirement.sh"

pip install "pytest-gremlins>=${PYTEST_GREMLINS_MINIMUM},<${PYTEST_GREMLINS_NEXT_MAJOR}"
