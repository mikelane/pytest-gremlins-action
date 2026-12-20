#!/usr/bin/env bash
set -euo pipefail

REPORT="coverage/gremlins/gremlins.json"

# shellcheck source=scripts/report-eligibility.sh
source "$(dirname "${BASH_SOURCE[0]}")/report-eligibility.sh"
# shellcheck source=scripts/pytest-gremlins-requirement.sh
source "$(dirname "${BASH_SOURCE[0]}")/pytest-gremlins-requirement.sh"

LIKELY_CAUSES="Likely causes: pytest-gremlins < ${PYTEST_GREMLINS_MINIMUM} (no JSON report, or no report for a run with zero gremlins), --gremlin-report was not passed with the json format, \
pytest-gremlins crashed before writing the report, or the baseline test run was not green."

fail() {
  echo "::error::$1 ${LIKELY_CAUSES}"
  exit 1
}

[[ -f "${REPORT}" ]] || fail "${REPORT} not found, so no mutation score can be computed."
[[ -s "${REPORT}" ]] || fail "${REPORT} is empty."
jq . "${REPORT}" > /dev/null 2>&1 || fail "${REPORT} is not valid JSON."

SUMMARY_PROBLEM=$(report_summary_problem "${REPORT}")
[[ -z "${SUMMARY_PROBLEM}" ]] || fail "${REPORT} has a missing or invalid summary field: ${SUMMARY_PROBLEM}."

# Every value below is written to GITHUB_OUTPUT or used in bash arithmetic, so each is checked against an
# anchored pattern even though report_summary_problem already vetted it: a newline here would add an output.
COUNT_PATTERN='^[0-9]+$'
SCORE_PATTERN='^[0-9]+(\.[0-9]+)?$' # the same pattern ratchet.sh applies to the score

require_count() {
  [[ "$2" =~ ${COUNT_PATTERN} ]] || fail "${REPORT} has a summary ${1} that is not a non-negative integer: '${2//$'\n'/ }'."
}

ZAPPED=$(report_count "${REPORT}" zapped)
SURVIVED=$(report_count "${REPORT}" survived)
TIMEOUT=$(report_count "${REPORT}" timeout)
TOTAL=$(report_count "${REPORT}" total)
PARDONED=$(report_count "${REPORT}" pardoned)
require_count zapped "${ZAPPED}"
require_count survived "${SURVIVED}"
require_count timeout "${TIMEOUT}"
require_count total "${TOTAL}"
require_count pardoned "${PARDONED}"
VERDICTS=$((ZAPPED + SURVIVED + TIMEOUT))
ELIGIBLE=$((TOTAL - PARDONED))
# Older pytest-gremlins versions have no error field: whatever got no verdict errored.
ERROR=$(jq -r --argjson derived "$((ELIGIBLE - VERDICTS))" '(.summary.error // $derived) | floor + 0' "${REPORT}")
require_count error "${ERROR}"

# Read raw, not through jq arithmetic, so a reported 90.0 stays "90.0" in the output and the ratchet file.
SCORE=$(jq -r '.summary.percentage' "${REPORT}")

EVALUATION_STATUS=$(jq -r '.summary.evaluation_status // empty' "${REPORT}")

write_outputs() {
  {
    [[ -z "${1:-}" ]] || echo "score=${SCORE}"
    echo "zapped=${ZAPPED}"
    echo "survived=${SURVIVED}"
    echo "timeout=${TIMEOUT}"
    echo "total=${TOTAL}"
    echo "pardoned=${PARDONED}"
    echo "error=${ERROR}"
    echo "scored=${2}"
  } >> "${GITHUB_OUTPUT}"
}

pass_without_score() {
  write_outputs "" false
  echo "Mutation score not computed: no gremlins were eligible (${TOTAL} total, ${PARDONED} pardoned). The ratchet is left unchanged."
  exit 0
}

fail_no_verdict() {
  echo "::error::no gremlin reached a verdict: ${ERROR} errored of ${ELIGIBLE} eligible. ${LIKELY_CAUSES}"
  exit 1
}

report_contradictory_status() {
  fail "${REPORT} is contradictory: evaluation_status '${EVALUATION_STATUS}' claims an evaluation, but no gremlins were eligible (${TOTAL} total, ${PARDONED} pardoned)."
}

report_contradictory_no_eligible_status() {
  fail "${REPORT} is contradictory: evaluation_status 'no_eligible_gremlins' claims nothing was eligible, but ${ELIGIBLE} of ${TOTAL} gremlins were eligible (${PARDONED} pardoned)."
}

# pytest-gremlins reports its own verdict on the run; older versions do not, so derive it from the counts.
if report_has_nothing_eligible "${REPORT}"; then
  pass_without_score
fi

case "${EVALUATION_STATUS}" in
  failed)
    echo "::error::pytest-gremlins reported evaluation_status 'failed': no gremlin reached a verdict (${ERROR} errored of ${ELIGIBLE} eligible). ${LIKELY_CAUSES}"
    exit 1
    ;;
  no_eligible_gremlins) report_contradictory_no_eligible_status ;;
  partial | complete)
    [[ "${ELIGIBLE}" -gt 0 ]] || report_contradictory_status
    [[ "${VERDICTS}" -gt 0 ]] || fail_no_verdict
    ;;
  "") [[ "${VERDICTS}" -gt 0 ]] || fail_no_verdict ;;
  *)
    echo "::error::unknown evaluation_status '${EVALUATION_STATUS}' in ${REPORT}; refusing to score a report this action does not understand. \
Upgrade pytest-gremlins-action to a release that supports this pytest-gremlins version, or pin pytest-gremlins to an older release."
    exit 1
    ;;
esac

[[ "${SCORE}" =~ ${SCORE_PATTERN} ]] ||
  fail "${REPORT} has a summary percentage the ratchet cannot compare: '${SCORE//$'\n'/ }' (write it as plain decimal digits)."

write_outputs score true

if [[ "${ERROR}" -gt 0 ]]; then
  echo "::warning::${ERROR} of ${ELIGIBLE} eligible gremlins errored and produced no verdict. They count against the score as not zapped. \
Check the pytest-gremlins output above for the errors."
fi

echo "Evaluation status: ${EVALUATION_STATUS:-not reported (derived from the counts)}"
echo "Mutation score: ${SCORE}% (${ZAPPED} zapped, ${SURVIVED} survived, ${TIMEOUT} timeout, ${ERROR} errored, ${PARDONED} pardoned out of ${TOTAL} total)"
