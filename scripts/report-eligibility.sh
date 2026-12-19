#!/usr/bin/env bash
# Sourced by parse-report.sh and pr-comment.sh so both decide "nothing eligible" the same way.

# Succeeds when the report has no gremlins to score. pytest-gremlins' evaluation_status wins when present;
# older reports are judged from the counts.
report_has_nothing_eligible() {
  local report="$1"
  jq -e '
    .summary as $s
    | if ($s.evaluation_status // "") == "" then ($s.total - $s.pardoned) <= 0
      else $s.evaluation_status == "no_eligible_gremlins" end
  ' "${report}" > /dev/null
}
