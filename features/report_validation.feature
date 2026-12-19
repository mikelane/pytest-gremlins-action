Feature: The action never turns a missing or unevaluated report into a passing score

  Background:
    Given a repository whose ratchet file `.gremlins-score` holds 80

  Scenario: A missing report fails the step and leaves the ratchet alone
    Given no gremlins report exists
    When the action parses the report and ratchets
    Then the script exits non-zero
    And the log has an error naming "pytest-gremlins < 1.5.1"
    And the log has an error naming "--gremlin-report"
    And no score output is written
    And the ratchet file still holds 80

  Scenario: An empty report fails the step
    Given the gremlins report is empty
    When the action parses the report and ratchets
    Then the script exits non-zero
    And the log has an error naming "crash"
    And no score output is written
    And the ratchet file still holds 80

  Scenario: A report that is not JSON fails the step
    Given the gremlins report contains "this is not json"
    When the action parses the report and ratchets
    Then the script exits non-zero
    And the log has an error naming "not valid JSON"
    And no score output is written
    And the ratchet file still holds 80

  Scenario Outline: A report with an unusable summary fails the step
    Given the gremlins report contains '<report>'
    When the action parses the report and ratchets
    Then the script exits non-zero
    And the log has an error naming "<field>"
    And no score output is written
    And the ratchet file still holds 80

    Examples:
      | report                                                                                        | field    |
      | {"results": []}                                                                               | summary  |
      | {"summary": {"percentage": 90.0, "zapped": 9, "survived": 1, "timeout": 0, "total": 10}}      | pardoned |
      | {"summary": {"percentage": "high", "zapped": 9, "survived": 1, "timeout": 0, "total": 10, "pardoned": 0}} | percentage |
      | {"summary": {"percentage": 90.0, "zapped": 9, "survived": 1, "timeout": 0, "total": 10, "pardoned": 0, "error": "many"}} | error |

  Scenario: A report where every gremlin errored fails the step
    Given a gremlins report with 5 total, 0 zapped, 0 survived, 0 timeout, 0 pardoned and 5 error
    When the action parses the report and ratchets
    Then the script exits non-zero
    And the log has an error naming "no gremlin reached a verdict: 5 errored"
    And no score output is written
    And the ratchet file still holds 80

  Scenario: Pardoned gremlins do not hide an all-error report
    Given a gremlins report with 5 total, 0 zapped, 0 survived, 0 timeout, 2 pardoned and 3 error
    When the action parses the report and ratchets
    Then the script exits non-zero
    And the log has an error naming "no gremlin reached a verdict: 3 errored"
    And the ratchet file still holds 80

  Scenario: An all-error report fails even without a ratchet file yet
    Given a repository with no ratchet file
    And a gremlins report with 4 total, 0 zapped, 0 survived, 0 timeout, 0 pardoned and 4 error
    When the action parses the report and ratchets
    Then the script exits non-zero
    And no ratchet file exists

  Scenario: An all-error report without an error field is still detected from the counts
    Given a gremlins report with 5 total, 0 zapped, 0 survived, 0 timeout, 0 pardoned and no error field
    When the action parses the report and ratchets
    Then the script exits non-zero
    And the log has an error naming "no gremlin reached a verdict: 5 errored"

  Scenario: A report with nothing eligible passes without moving the ratchet
    Given a gremlins report with 0 total, 0 zapped, 0 survived, 0 timeout, 0 pardoned and 0 error
    When the action parses the report and ratchets
    Then the script exits zero
    And the log says "no gremlins were eligible"
    And no score output is written
    And the ratchet file still holds 80

  Scenario: A report where everything is pardoned passes without moving the ratchet
    Given a gremlins report with 3 total, 0 zapped, 0 survived, 0 timeout, 3 pardoned and 0 error
    When the action parses the report and ratchets
    Then the script exits zero
    And the log says "no gremlins were eligible"
    And the ratchet file still holds 80

  Scenario: A report with verdicts raises the ratchet
    Given a gremlins report with 10 total, 9 zapped, 1 survived, 0 timeout, 0 pardoned and 0 error scoring 90.0
    When the action parses the report and ratchets
    Then the script exits zero
    And the score output is 90.0
    And the ratchet file holds 90.0

  Scenario: Some errors alongside verdicts still pass and are reported
    Given a gremlins report with 10 total, 4 zapped, 1 survived, 0 timeout, 0 pardoned and 5 error scoring 80.0
    When the action parses the report and ratchets
    Then the script exits zero
    And the error output is 5
    And the ratchet file still holds 80

  Scenario: Evaluation status "failed" fails the step even when the counts look fine
    Given a gremlins report with 10 total, 9 zapped, 1 survived, 0 timeout, 0 pardoned and 0 error scoring 90.0
    And the report summary says evaluation_status is "failed"
    When the action parses the report and ratchets
    Then the script exits non-zero
    And the log has an error naming "evaluation_status 'failed'"
    And no score output is written
    And the ratchet file still holds 80

  Scenario: Evaluation status "no_eligible_gremlins" passes without moving the ratchet
    Given a gremlins report with 10 total, 9 zapped, 1 survived, 0 timeout, 0 pardoned and 0 error scoring 90.0
    And the report summary says evaluation_status is "no_eligible_gremlins"
    When the action parses the report and ratchets
    Then the script exits zero
    And the log says "no gremlins were eligible"
    And no score output is written
    And the ratchet file still holds 80

  Scenario Outline: Evaluation status "<status>" is scored like any report with verdicts
    Given a gremlins report with 10 total, 8 zapped, 1 survived, 0 timeout, 0 pardoned and 1 error scoring 88.0
    And the report summary says evaluation_status is "<status>"
    When the action parses the report and ratchets
    Then the script exits zero
    And the score output is 88.0
    And the error output is 1
    And the ratchet file holds 88.0

    Examples:
      | status   |
      | partial  |
      | complete |

  Scenario: An unknown evaluation status fails closed naming the value
    Given a gremlins report with 10 total, 9 zapped, 1 survived, 0 timeout, 0 pardoned and 0 error scoring 90.0
    And the report summary says evaluation_status is "mystery"
    When the action parses the report and ratchets
    Then the script exits non-zero
    And the log has an error naming "evaluation_status 'mystery'"
    And the ratchet file still holds 80

  Scenario: The PR comment shows the error count and a note when gremlins errored
    Given a gremlins report with 10 total, 4 zapped, 1 survived, 0 timeout, 0 pardoned and 5 error scoring 80.0
    When the PR comment is built
    Then the comment has a table row "| Errored | 5 |"
    And the comment says "5 gremlins errored and were not evaluated"

  Scenario: The PR comment has no error note when nothing errored
    Given a gremlins report with 10 total, 9 zapped, 1 survived, 0 timeout, 0 pardoned and 0 error scoring 90.0
    When the PR comment is built
    Then the comment has a table row "| Errored | 0 |"
    And the comment does not say "errored"

  Scenario: The PR comment says no score was computed when nothing was eligible
    Given a gremlins report with 3 total, 0 zapped, 0 survived, 0 timeout, 3 pardoned and 0 error
    When the PR comment is built
    Then the comment says "No score was computed because no gremlins were eligible"
    And the comment does not say "Score:"
    And the comment does not say "threshold"
    And the comment has a table row "| Pardoned | 3 |"

  Scenario: The PR comment honors a no_eligible_gremlins evaluation status
    Given a gremlins report with 10 total, 9 zapped, 1 survived, 0 timeout, 0 pardoned and 0 error scoring 90.0
    And the report summary says evaluation_status is "no_eligible_gremlins"
    When the PR comment is built
    Then the comment says "No score was computed because no gremlins were eligible"
    And the comment does not say "Score:"
