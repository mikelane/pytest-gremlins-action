#!/usr/bin/env bash
set -euo pipefail

# shellcheck source=/dev/null
source "$(dirname "${BASH_SOURCE[0]}")/pytest-gremlins-requirement.env"

pip install "pytest-gremlins>=${PYTEST_GREMLINS_MINIMUM},<${PYTEST_GREMLINS_NEXT_MAJOR}"
