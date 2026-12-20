#!/usr/bin/env bash

# Sourced by scripts that put caller-supplied text into a workflow command.
# Workflow commands end at a newline and treat % as an escape, so the text is escaped the way the runner expects
# instead of being allowed to start a command of its own.
escape_workflow_command_data() {
  local data="$1"
  data="${data//'%'/'%25'}"
  data="${data//$'\r'/'%0D'}"
  data="${data//$'\n'/'%0A'}"
  printf '%s' "${data}"
}
