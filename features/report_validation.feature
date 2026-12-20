Feature: The action never turns a missing or unevaluated report into a passing score

  Background:
    Given a repository whose ratchet file `.gremlins-score` holds 80

  Scenario: A missing report fails the step and leaves the ratchet alone
    Given no gremlins report exists
    When the action parses the report and ratchets
    Then the parse step fails and the ratchet step never runs
    And the log has an error naming "gremlins.json not found"
    And the log has an error naming the minimum pytest-gremlins version
    And the log has an error naming "--gremlin-report"
    And no step outputs are written
    And the ratchet file still holds 80

  Scenario: An empty report fails the step
    Given the gremlins report is empty
    When the action parses the report and ratchets
    Then the parse step fails and the ratchet step never runs
    And the log has an error naming "gremlins.json is empty"
    And the log has an error naming "crashed before writing the report"
    And no step outputs are written
    And the ratchet file still holds 80

  Scenario Outline: A report that is not JSON fails the step
    Given the gremlins report contains '<report>'
    When the action parses the report and ratchets
    Then the parse step fails and the ratchet step never runs
    And the log has an error naming "gremlins.json is not valid JSON"
    And no step outputs are written
    And the ratchet file still holds 80

    Examples:
      | report                                 |
      | this is not json                       |
      | {"summary": {"percentage": 90.0,       |

  Scenario Outline: A report with an unusable summary fails the step
    Given the gremlins report contains '<report>'
    When the action parses the report and ratchets
    Then the parse step fails and the ratchet step never runs
    And the log has an error naming "summary field: <field>."
    And no step outputs are written
    And the ratchet file still holds 80

    Examples:
      | report                                                                                                                   | field      |
      | []                                                                                                                       | summary    |
      | {"results": []}                                                                                                          | summary    |
      | null                                                                                                                     | summary    |
      | {"summary": []}                                                                                                          | summary    |
      | {"summary": {"zapped": 9, "survived": 1, "timeout": 0, "total": 10, "pardoned": 0}}                                      | percentage |
      | {"summary": {"percentage": 90.0, "survived": 1, "timeout": 0, "total": 10, "pardoned": 0}}                               | zapped     |
      | {"summary": {"percentage": 90.0, "zapped": 9, "timeout": 0, "total": 10, "pardoned": 0}}                                 | survived   |
      | {"summary": {"percentage": 90.0, "zapped": 9, "survived": 1, "total": 10, "pardoned": 0}}                                | timeout    |
      | {"summary": {"percentage": 90.0, "zapped": 9, "survived": 1, "timeout": 0, "pardoned": 0}}                               | total      |
      | {"summary": {"percentage": 90.0, "zapped": 9, "survived": 1, "timeout": 0, "total": 10}}                                 | pardoned   |
      | {"summary": {"percentage": "high", "zapped": 9, "survived": 1, "timeout": 0, "total": 10, "pardoned": 0}}                | percentage |
      | {"summary": {"percentage": 90.0, "zapped": 9, "survived": 1, "timeout": 0, "total": 10, "pardoned": 0, "error": "many"}} | error      |

  Scenario: A report where every gremlin errored fails the step
    Given a gremlins report with 5 total, 0 zapped, 0 survived, 0 timeout, 0 pardoned and 5 error
    When the action parses the report and ratchets
    Then the parse step fails and the ratchet step never runs
    And the log has an error naming "no gremlin reached a verdict: 5 errored of 5 eligible"
    And no step outputs are written
    And the ratchet file still holds 80

  Scenario: Pardoned gremlins do not hide an all-error report
    Given a gremlins report with 5 total, 0 zapped, 0 survived, 0 timeout, 2 pardoned and 3 error
    When the action parses the report and ratchets
    Then the parse step fails and the ratchet step never runs
    And the log has an error naming "no gremlin reached a verdict: 3 errored of 3 eligible"
    And no step outputs are written
    And the ratchet file still holds 80

  Scenario: An all-error report fails even without a ratchet file yet
    Given a repository with no ratchet file
    And a gremlins report with 4 total, 0 zapped, 0 survived, 0 timeout, 0 pardoned and 4 error
    When the action parses the report and ratchets
    Then the parse step fails and the ratchet step never runs
    And the log has an error naming "no gremlin reached a verdict: 4 errored of 4 eligible"
    And no step outputs are written
    And no ratchet file exists

  Scenario: An all-error report without an error field is still detected from the counts
    Given a gremlins report with 5 total, 0 zapped, 0 survived, 0 timeout, 0 pardoned and no error field
    When the action parses the report and ratchets
    Then the parse step fails and the ratchet step never runs
    And the log has an error naming "no gremlin reached a verdict: 5 errored of 5 eligible"
    And no step outputs are written
    And the ratchet file still holds 80

  Scenario: A report with nothing eligible passes without moving the ratchet
    Given a gremlins report with 0 total, 0 zapped, 0 survived, 0 timeout, 0 pardoned and 0 error scoring 100.0
    When the action parses the report and ratchets
    Then the parse and ratchet steps both pass
    And the log has no error
    And the log says "no gremlins were eligible"
    And no score output is written
    And the output "scored" is "false"
    And the output "passed" is "true"
    And the output "threshold" is "80"
    And the ratchet file still holds 80

  Scenario: A report where everything is pardoned passes without moving the ratchet
    Given a gremlins report with 3 total, 0 zapped, 0 survived, 0 timeout, 3 pardoned and 0 error scoring 100.0
    When the action parses the report and ratchets
    Then the parse and ratchet steps both pass
    And the log has no error
    And the log says "no gremlins were eligible"
    And no score output is written
    And the output "scored" is "false"
    And the output "pardoned" is "3"
    And the ratchet file still holds 80

  Scenario: A report with nothing eligible creates no ratchet file on the first run
    Given a repository with no ratchet file
    And a gremlins report with 0 total, 0 zapped, 0 survived, 0 timeout, 0 pardoned and 0 error scoring 100.0
    When the action parses the report and ratchets
    Then the parse and ratchet steps both pass
    And no score output is written
    And the output "scored" is "false"
    And no ratchet file exists

  Scenario: A report with verdicts raises the ratchet
    Given a gremlins report with 10 total, 9 zapped, 1 survived, 0 timeout, 0 pardoned and 0 error scoring 90.0
    When the action parses the report and ratchets
    Then the parse and ratchet steps both pass
    And the log has no error
    And the score output is 90.0
    And the output "scored" is "true"
    And the output "passed" is "true"
    And the error output is 0
    And the ratchet file is raised to 90.0, committed and pushed

  Scenario: A raised score on a detached HEAD passes without touching git
    Given the clone is on a detached HEAD
    And a gremlins report with 10 total, 9 zapped, 1 survived, 0 timeout, 0 pardoned and 0 error scoring 90.0
    When the action parses the report and ratchets
    Then the parse and ratchet steps both pass
    And the log has no error
    And the log says "::notice::"
    And the log says "detached"
    And the output "passed" is "true"
    And the output "threshold" is "80"
    And the ratchet file still holds 80

  Scenario: A report with verdicts below the ratchet fails without lowering it
    Given a gremlins report with 10 total, 7 zapped, 3 survived, 0 timeout, 0 pardoned and 0 error scoring 70.0
    When the action parses the report and ratchets
    Then the parse step passes and the ratchet step fails
    And the log has an error naming "Mutation score 70.0% is below ratchet threshold 80%"
    And the output "passed" is "false"
    And the ratchet file still holds 80

  Scenario: Some errors alongside verdicts still pass and are reported
    Given a gremlins report with 10 total, 4 zapped, 1 survived, 0 timeout, 0 pardoned and 5 error scoring 80.0
    When the action parses the report and ratchets
    Then the parse and ratchet steps both pass
    And the score output is 80.0
    And the output "scored" is "true"
    And the error output is 5
    And the log says "5 errored"
    And the ratchet file still holds 80

  Scenario: Errors are derived from the counts when the report has no error field
    Given a gremlins report with 10 total, 4 zapped, 1 survived, 0 timeout, 0 pardoned and no error field scoring 85.0
    When the action parses the report and ratchets
    Then the parse and ratchet steps both pass
    And the score output is 85.0
    And the error output is 5
    And the ratchet file is raised to 85.0, committed and pushed

  Scenario: Evaluation status "failed" fails the step even when the counts look fine
    Given a gremlins report with 10 total, 9 zapped, 1 survived, 0 timeout, 0 pardoned and 0 error scoring 90.0
    And the report summary says evaluation_status is "failed"
    When the action parses the report and ratchets
    Then the parse step fails and the ratchet step never runs
    And the log has an error naming "evaluation_status 'failed'"
    And no step outputs are written
    And the ratchet file still holds 80

  Scenario: Evaluation status "no_eligible_gremlins" with eligible gremlins is a contradictory report
    Given a gremlins report with 10 total, 9 zapped, 1 survived, 0 timeout, 0 pardoned and 0 error scoring 90.0
    And the report summary says evaluation_status is "no_eligible_gremlins"
    When the action parses the report and ratchets
    Then the parse step fails and the ratchet step never runs
    And the log has an error naming "contradictory"
    And no step outputs are written
    And the ratchet file still holds 80

  Scenario: Evaluation status "no_eligible_gremlins" with eligible gremlins and no verdicts is a contradictory report
    Given a gremlins report with 10 total, 0 zapped, 10 survived, 0 timeout, 0 pardoned and 0 error scoring 0.0
    And the report summary says evaluation_status is "no_eligible_gremlins"
    When the action parses the report and ratchets
    Then the parse step fails and the ratchet step never runs
    And the log has an error naming "contradictory"
    And the ratchet file still holds 80

  Scenario: Evaluation status "no_eligible_gremlins" passes without moving the ratchet when everything is pardoned
    Given a gremlins report with 10 total, 0 zapped, 0 survived, 0 timeout, 10 pardoned and 0 error scoring 100.0
    And the report summary says evaluation_status is "no_eligible_gremlins"
    When the action parses the report and ratchets
    Then the parse and ratchet steps both pass
    And the log says "no gremlins were eligible"
    And no score output is written
    And the output "scored" is "false"
    And the ratchet file still holds 80

  Scenario: Errored gremlins are not described as left out of a score that counts them
    Given a gremlins report with 2 total, 1 zapped, 0 survived, 0 timeout, 0 pardoned and 1 error scoring 50.0
    And the report summary says evaluation_status is "partial"
    When the action parses the report and ratchets
    Then the score output is 50.0
    And the log says "count against the score"
    And the log does not say "left out of the score"

  Scenario Outline: Evaluation status "<status>" is scored like any report with verdicts
    Given a gremlins report with 10 total, 8 zapped, 1 survived, 0 timeout, 0 pardoned and 1 error scoring 88.0
    And the report summary says evaluation_status is "<status>"
    When the action parses the report and ratchets
    Then the parse and ratchet steps both pass
    And the score output is 88.0
    And the error output is 1
    And the output "scored" is "true"
    And the ratchet file is raised to 88.0, committed and pushed

    Examples:
      | status   |
      | partial  |
      | complete |

  Scenario Outline: Evaluation status "<status>" with no verdicts fails instead of scoring 100
    Given a gremlins report with 5 total, 0 zapped, 0 survived, 0 timeout, 0 pardoned and 5 error scoring 100.0
    And the report summary says evaluation_status is "<status>"
    When the action parses the report and ratchets
    Then the parse step fails and the ratchet step never runs
    And the log has an error naming "no gremlin reached a verdict: 5 errored of 5 eligible"
    And no step outputs are written
    And the ratchet file still holds 80

    Examples:
      | status   |
      | partial  |
      | complete |

  Scenario Outline: Evaluation status "<status>" with nothing eligible is a contradictory report
    Given a gremlins report with 0 total, 0 zapped, 0 survived, 0 timeout, 0 pardoned and 0 error scoring 100.0
    And the report summary says evaluation_status is "<status>"
    When the action parses the report and ratchets
    Then the parse step fails and the ratchet step never runs
    And the log has an error naming "contradictory"
    And no step outputs are written
    And the ratchet file still holds 80

    Examples:
      | status   |
      | partial  |
      | complete |

  Scenario: An unknown evaluation status fails closed naming the value
    Given a gremlins report with 10 total, 9 zapped, 1 survived, 0 timeout, 0 pardoned and 0 error scoring 90.0
    And the report summary says evaluation_status is "mystery"
    When the action parses the report and ratchets
    Then the parse step fails and the ratchet step never runs
    And the log has an error naming "unknown evaluation_status 'mystery'"
    And no step outputs are written
    And the ratchet file still holds 80

  Scenario: The PR comment shows the score and threshold when gremlins were evaluated
    Given a gremlins report with 10 total, 9 zapped, 1 survived, 0 timeout, 0 pardoned and 0 error scoring 90.0
    When the PR comment is built
    Then the comment says "**Score: 90.0%** (threshold: 80%)"
    And the comment has a table row "| Zapped | 9 |"
    And the comment has a table row "| Survived | 1 |"
    And the comment does not say "No score was computed"

  Scenario: The PR comment shows the error count and a note when gremlins errored
    Given a gremlins report with 10 total, 4 zapped, 1 survived, 0 timeout, 0 pardoned and 5 error scoring 80.0
    When the PR comment is built
    Then the comment has a table row "| Errored | 5 |"
    And the comment says "5 gremlins errored and produced no verdict"

  Scenario: The PR comment derives the error count when the report has no error field
    Given a gremlins report with 10 total, 4 zapped, 1 survived, 0 timeout, 0 pardoned and no error field scoring 80.0
    When the PR comment is built
    Then the comment has a table row "| Errored | 5 |"
    And the comment says "5 gremlins errored and produced no verdict"

  Scenario: The PR comment does not claim errored gremlins are not part of a score that counts them
    Given a gremlins report with 2 total, 1 zapped, 0 survived, 0 timeout, 0 pardoned and 1 error scoring 50.0
    And the report summary says evaluation_status is "partial"
    When the PR comment is built
    Then the comment says "**Score: 50.0%**"
    And the comment says "count against the score"
    And the comment does not say "not part of the score"

  Scenario: The PR comment has no error note when nothing errored
    Given a gremlins report with 10 total, 9 zapped, 1 survived, 0 timeout, 0 pardoned and 0 error scoring 90.0
    When the PR comment is built
    Then the comment has a table row "| Errored | 0 |"
    And the comment does not say "errored"

  Scenario: The PR comment says no score was computed when nothing was eligible
    Given a gremlins report with 3 total, 0 zapped, 0 survived, 0 timeout, 3 pardoned and 0 error scoring 100.0
    When the PR comment is built
    Then the comment says "No score was computed because no gremlins were eligible"
    And the comment does not say "Score:"
    And the comment does not say "threshold"
    And the comment has a table row "| Pardoned | 3 |"

  Scenario: The PR comment honors a no_eligible_gremlins evaluation status
    Given a gremlins report with 10 total, 0 zapped, 0 survived, 0 timeout, 10 pardoned and 0 error scoring 100.0
    And the report summary says evaluation_status is "no_eligible_gremlins"
    When the PR comment is built
    Then the comment says "No score was computed because no gremlins were eligible"
    And the comment does not say "Score:"

  Scenario: No PR comment is posted when the report is missing
    Given no gremlins report exists
    When the PR comment is built
    Then no PR comment is posted
    And the log says "not found; not posting a PR comment"

  Scenario: The README does not promise that every no_eligible_gremlins report passes
    Given a gremlins report with 10 total, 9 zapped, 1 survived, 0 timeout, 0 pardoned and 0 error scoring 90.0
    And the report summary says evaluation_status is "no_eligible_gremlins"
    When the action parses the report and ratchets
    Then the parse step fails and the ratchet step never runs
    And the README does not say "`failed` fails, `no_eligible_gremlins` passes without a score,"
