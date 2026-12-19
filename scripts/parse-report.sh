#!/usr/bin/env bash
set -euo pipefail

REPORT="coverage/gremlins/gremlins.json"

# shellcheck source=scripts/report-eligibility.sh
source "$(dirname "${BASH_SOURCE[0]}")/report-eligibility.sh"

LIKELY_CAUSES="Likely causes: pytest-gremlins < 1.5.1 (no JSON report), --gremlin-report was not passed with the json format, \
pytest-gremlins crashed before writing the report, or the baseline test run was not green."

fail() {
  echo "::error::$1 ${LIKELY_CAUSES}"
  exit 1
}

REQUIRED_NUMERIC_FIELDS='["percentage","zapped","survived","timeout","total","pardoned"]'

[[ -f "${REPORT}" ]] || fail "${REPORT} not found, so no mutation score can be computed."
[[ -s "${REPORT}" ]] || fail "${REPORT} is empty."
jq -e . "${REPORT}" > /dev/null 2>&1 || fail "${REPORT} is not valid JSON."

SUMMARY_PROBLEM=$(jq -r --argjson fields "${REQUIRED_NUMERIC_FIELDS}" '
  if (type != "object") or ((.summary | type) != "object") then "summary"
  else
    .summary as $s
    | ([$fields[] | select(($s[.] | type) != "number")]
       + (if ($s | has("error")) and ($s.error | type) != "number" then ["error"] else [] end))
    | first // empty
  end
' "${REPORT}")
[[ -z "${SUMMARY_PROBLEM}" ]] || fail "${REPORT} has a missing or non-numeric summary field: ${SUMMARY_PROBLEM}."

read_summary() { jq -r ".summary.$1" "${REPORT}"; }

SCORE=$(read_summary percentage)
ZAPPED=$(read_summary zapped)
SURVIVED=$(read_summary survived)
TIMEOUT=$(read_summary timeout)
TOTAL=$(read_summary total)
PARDONED=$(read_summary pardoned)
VERDICTS=$((ZAPPED + SURVIVED + TIMEOUT))
ELIGIBLE=$((TOTAL - PARDONED))
# Older pytest-gremlins versions have no error field: whatever got no verdict errored.
ERROR=$(jq -r --argjson derived "$((ELIGIBLE - VERDICTS))" '.summary.error // $derived' "${REPORT}")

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
    echo "evaluated=${2}"
  } >> "${GITHUB_OUTPUT}"
}

report_nothing_eligible() {
  write_outputs "" false
  echo "Mutation score not computed: no gremlins were eligible (${TOTAL} total, ${PARDONED} pardoned). The ratchet is left unchanged."
  exit 0
}

report_no_verdict() {
  echo "::error::no gremlin reached a verdict: ${ERROR} errored of ${ELIGIBLE} eligible. ${LIKELY_CAUSES}"
  exit 1
}

# pytest-gremlins reports its own verdict on the run; older versions do not, so derive it from the counts.
if report_has_nothing_eligible "${REPORT}"; then
  report_nothing_eligible
fi

case "${EVALUATION_STATUS}" in
  failed)
    echo "::error::pytest-gremlins reported evaluation_status 'failed': no gremlin reached a verdict (${ERROR} errored of ${ELIGIBLE} eligible). ${LIKELY_CAUSES}"
    exit 1
    ;;
  partial | complete) ;;
  "") [[ "${VERDICTS}" -gt 0 ]] || report_no_verdict ;;
  *)
    echo "::error::unknown evaluation_status '${EVALUATION_STATUS}' in ${REPORT}; refusing to score a report this action does not understand."
    exit 1
    ;;
esac

write_outputs score true

echo "Mutation score: ${SCORE}% (${ZAPPED} zapped, ${SURVIVED} survived, ${TIMEOUT} timeout, ${ERROR} errored, ${PARDONED} pardoned out of ${TOTAL} total)"
