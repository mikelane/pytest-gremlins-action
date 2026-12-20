Feature: The deprecated python-version input warns only when a caller sets it

  The action never installs or selects a Python: callers set one up with actions/setup-python. The
  python-version input is kept so existing workflows still run, and it is deprecated.

  Background:
    Given the action definition in action.yml

  Scenario: The input description says it is deprecated and does nothing
    When I read the description of the "python-version" input
    Then the description says the input is deprecated
    And the description says the action does not use it

  Scenario: The deprecation check runs before the install step
    When I read the "Warn about deprecated inputs" step
    Then it runs the "warn-deprecated-inputs.sh" script
    And its environment maps "INPUT_PYTHON_VERSION" to "inputs.python-version"
    And it runs before the "Install pytest-gremlins" step

  Scenario: A caller that leaves the input at its default sees no warning
    When the deprecation check runs with python-version set to the default declared in action.yml
    Then the check succeeds
    And the log has no warning

  Scenario: A caller that sets no value sees no warning
    When the deprecation check runs with python-version unset
    Then the check succeeds
    And the log has no warning

  Scenario Outline: A caller that sets another value is warned and the run continues
    When the deprecation check runs with python-version set to "<value>"
    Then the check succeeds
    And the log has a warning naming "python-version"
    And the log has a warning naming "deprecated"
    And the log has a warning naming "actions/setup-python"
    And the log has a warning naming "<value>"

    Examples:
      | value  |
      | 3.11   |
      | 3.13   |
      | 3.12.1 |
      | 3.9    |

  Scenario: The README lists the input as deprecated
    Then the README marks the python-version input as deprecated
