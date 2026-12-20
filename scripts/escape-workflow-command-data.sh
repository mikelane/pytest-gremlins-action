#!/usr/bin/env bash

# Sourced by scripts that put caller-supplied text into a workflow command.
# Workflow commands end at a newline and treat % as an escape, so the text is escaped the way the runner expects
# instead of being allowed to start a command of its own.
escape_workflow_command_data() {
  local data="$1"
  # The patterns are held in variables because bash 3.2, the /bin/bash on macOS, keeps the single quotes of
  # ${data//'%'/'%25'} literally when the expansion sits inside double quotes; bash 5 drops them.
  local percent='%' carriage_return=$'\r' line_feed=$'\n'
  data="${data//"${percent}"/%25}"
  data="${data//"${carriage_return}"/%0D}"
  data="${data//"${line_feed}"/%0A}"
  printf '%s' "${data}"
}
