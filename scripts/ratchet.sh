#!/usr/bin/env bash
set -euo pipefail

SCORE="${INPUT_SCORE}"
RATCHET_FILE="${INPUT_RATCHET_FILE}"
SCORED="${INPUT_SCORED:-true}"

# Read current threshold (default 0 on first run)
read_threshold() {
  if [[ -f "${RATCHET_FILE}" ]]; then
    tr -d '[:space:]' < "${RATCHET_FILE}"
  else
    echo "0"
  fi
}

case "${SCORED}" in
  true | false) ;;
  *)
    echo "::error::INPUT_SCORED must be 'true' or 'false', got '${SCORED}'"
    exit 1
    ;;
esac

# Read in its own statement, not inside echo, so a failing read stops the script under set -e.
THRESHOLD=$(read_threshold)

# Validate threshold is numeric before it reaches GITHUB_OUTPUT on either path
if [[ ! "${THRESHOLD}" =~ ^[0-9]+(\.[0-9]+)?$ ]]; then
  echo "::error::THRESHOLD must be numeric, got '${THRESHOLD}'"
  exit 1
fi

# A run with no eligible gremlins has no score; it must neither fail nor move the ratchet
if [[ "${SCORED}" = "false" ]]; then
  echo "passed=true" >> "${GITHUB_OUTPUT}"
  echo "threshold=${THRESHOLD}" >> "${GITHUB_OUTPUT}"
  echo "No gremlins were eligible; leaving ${RATCHET_FILE} unchanged"
  exit 0
fi

# Validate score is numeric
if [[ ! "${SCORE}" =~ ^[0-9]+(\.[0-9]+)?$ ]]; then
  echo "::error::SCORE must be numeric, got '${SCORE}'"
  exit 1
fi

echo "Current score: ${SCORE}%, threshold: ${THRESHOLD}%"

# Compare using awk for float comparison (pass variables safely via -v)
PASSED=$(awk -v score="${SCORE}" -v threshold="${THRESHOLD}" 'BEGIN { print (score >= threshold) ? "true" : "false" }')
echo "passed=${PASSED}" >> "${GITHUB_OUTPUT}"
echo "threshold=${THRESHOLD}" >> "${GITHUB_OUTPUT}"

if [[ "${PASSED}" = "false" ]]; then
  echo "::error::Mutation score ${SCORE}% is below ratchet threshold ${THRESHOLD}%"
  exit 1
fi

# Update ratchet file if score improved
IMPROVED=$(awk -v score="${SCORE}" -v threshold="${THRESHOLD}" 'BEGIN { print (score > threshold) ? "true" : "false" }')

if [[ "${IMPROVED}" = "true" ]]; then
  # A pull_request checkout is a detached HEAD, where there is no branch to commit to or push.
  if ! git symbolic-ref -q HEAD > /dev/null; then
    echo "::notice::Score improved from ${THRESHOLD}% to ${SCORE}%, but the ratchet only moves on a branch push (for example the default branch), so ${RATCHET_FILE} was not updated on this detached checkout"
    exit 0
  fi

  echo "${SCORE}" > "${RATCHET_FILE}"
  echo "Score improved from ${THRESHOLD}% to ${SCORE}% — updating ${RATCHET_FILE}"

  # Auto-commit the updated ratchet file
  git config user.name "github-actions[bot]"
  git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
  git add "${RATCHET_FILE}"
  git commit -m "chore: update mutation score to ${SCORE}%"
  git push origin HEAD
  echo "Committed and pushed updated ${RATCHET_FILE}"
else
  echo "Score unchanged at ${SCORE}%"
fi
