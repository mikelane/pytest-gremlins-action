#!/usr/bin/env bash
# shellcheck disable=SC2034  # the sourcing scripts and the BDD scenarios read these variables
# The one place the supported pytest-gremlins range is written down. Sourced by the install, version-check and
# parse scripts, and sourced by the BDD scenarios to read the values.
#
# PYTEST_GREMLINS_MINIMUM is the first release that writes every report field the scripts require and supports
# every documented path; the scenarios tie it to features/report_contract_releases.json.
# PYTEST_GREMLINS_NEXT_MAJOR is the exclusive upper bound.
PYTEST_GREMLINS_MINIMUM=1.14.0
PYTEST_GREMLINS_NEXT_MAJOR=2
