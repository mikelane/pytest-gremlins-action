Feature: The deprecated python-version input warns only when a caller sets it

  The action never installs or selects a Python: callers set one up with actions/setup-python. The
  python-version input is kept so existing workflows still run, and it is deprecated.

  Background:
    Given the action definition in action.yml

  Scenario: The input description says it is deprecated and does nothing
    When I read the description of the "python-version" input
    Then the description says the input is deprecated
    And the description says the action does not use it
    And the description says the input will be removed in v2

  Scenario: The input defaults to an empty value so that only a caller who sets it is warned
    Then the declared default of the "python-version" input is empty

  Scenario: The deprecation check runs before the install step
    When I read the "Warn about deprecated inputs" step
    Then it runs the "warn-deprecated-inputs.sh" script
    And its environment maps "INPUT_PYTHON_VERSION" to "inputs.python-version"
    And it runs before the "Install pytest-gremlins" step

  Scenario: A caller that leaves the input at its default sees no warning
    When the deprecation check runs with python-version set to the default declared in action.yml
    Then the check succeeds
    And the log has no warning

  Scenario: A caller that sets an empty value sees no warning
    When the deprecation check runs with python-version set to an empty string
    Then the check succeeds
    And the log has no warning

  Scenario: A caller that leaves the variable unset sees no warning
    When the deprecation check runs with python-version unset
    Then the check succeeds
    And the log has no warning

  Scenario Outline: A caller that sets another value is warned and the run continues
    When the deprecation check runs with python-version set to "<value>"
    Then the check succeeds
    And the log has a warning naming "python-version"
    And the log has a warning naming "deprecated"
    And the log has a warning naming "actions/setup-python"
    And the log has a warning naming "will be removed in v2"
    And the log has a warning naming "<value>"

    Examples:
      | value  |
      | 3.12   |
      | 3.11   |
      | 3.13   |
      | 3.12.1 |
      | 3.9    |

  Scenario: A value that contains a line break cannot start another workflow command
    When the deprecation check runs with a python-version of "3.11" followed by a line "::error::injected"
    Then the check succeeds
    And the log has exactly one workflow command
    And the log has a warning naming "3.11"
    And no line of the log starts with "::error::"

  Scenario: A percent sign in the value is escaped the way workflow commands expect
    When the deprecation check runs with python-version set to "3.1%1"
    Then the check succeeds
    And the log has a warning naming "3.1%251"

  Scenario: The escaping helper escapes the same way under the bash 3.2 that macOS ships
    When the escaping helper runs under "/bin/bash" on text with a percent sign and a line break
    Then the escaped text is "a%25b%0D%0Ac"

  Scenario: The README lists the input as deprecated
    Then the README marks the python-version input as deprecated
