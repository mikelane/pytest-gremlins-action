#!/usr/bin/env bash
# Sourced by parse-report.sh and pr-comment.sh so both validate the report and decide "nothing eligible" the same way.

# Prints the first problem that makes the report unusable, or nothing when it is usable. Every value the
# callers feed to bash arithmetic, GITHUB_OUTPUT, workflow commands or the PR comment is checked here first:
# - the file is exactly one JSON document (two concatenated documents make every jq read return two lines);
# - every count is a non-negative integer no larger than 2^53 - 1 (bash arithmetic rejects 9.0 and 1e300);
# - percentage is a number from 0 to 100;
# - evaluation_status, when present, is a plain identifier (it is echoed into ::error:: lines, where a
#   newline would start a new workflow command);
# - the verdict, error and pardoned counts do not add up to more than the total (a derived error count
#   would go negative).
report_summary_problem() {
  local report="$1"
  jq -r -s '
    def count_ok: type == "number" and . == floor and . >= 0 and . <= 9007199254740991;
    if length != 1 then "the file (it must hold exactly one JSON document)"
    elif (.[0] | type) != "object" or (.[0].summary | type) != "object" then "summary"
    else
      .[0].summary as $s
      | ["zapped", "survived", "timeout", "total", "pardoned"] as $counts
      | ([$counts[] | select($s[.] | count_ok | not)]
         + (if ($s.percentage | type) != "number" or $s.percentage < 0 or $s.percentage > 100
            then ["percentage"] else [] end)
         + (if ($s | has("error")) and ($s.error | count_ok | not) then ["error"] else [] end)
         + (if ($s.evaluation_status | type) as $t
               | $t != "null" and ($t != "string" or ($s.evaluation_status | test("^[A-Za-z0-9_-]*$") | not))
            then ["evaluation_status"] else [] end)) as $bad
      | if ($bad | length) > 0 then $bad[0]
        elif $s.zapped + $s.survived + $s.timeout + $s.pardoned + ($s.error // 0) > $s.total
        then "total (smaller than zapped + survived + timeout + error + pardoned)"
        else empty end
    end
  ' "${report}" 2> /dev/null || echo "the file (it is not valid JSON)"
}

# Prints a summary count as a plain integer. jq keeps a literal 9.0 as "9.0", which bash arithmetic rejects;
# floor turns it into 9, and + 0 turns -0 into 0. Call only after report_summary_problem passed.
report_count() {
  jq -r ".summary.$2 | floor + 0" "$1"
}

# Succeeds when the counts say nothing is eligible (total - pardoned is 0, as pytest-gremlins defines
# no_eligible_gremlins) and the evaluation_status, when present, agrees. A status that disagrees with the
# counts is never trusted to skip scoring; parse-report.sh fails on it.
report_has_nothing_eligible() {
  local report="$1"
  jq -e '
    .summary as $s
    | ($s.total - $s.pardoned) <= 0
      and (($s.evaluation_status // "") | . == "" or . == "no_eligible_gremlins")
  ' "${report}" > /dev/null
}
