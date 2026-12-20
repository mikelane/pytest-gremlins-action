Feature: The action states one minimum pytest-gremlins version and fails clearly below it

  The minimum is the first pytest-gremlins release that writes every report field the scripts require.
  scripts/pytest-gremlins-requirement.sh is the only place it is written down in code.

  Background:
    Given the action definition in action.yml

  Scenario: The minimum is written in one place
    Then no script or action.yml repeats the minimum version as a literal
    And no script or action.yml writes a pytest-gremlins version requirement as a literal

  Scenario: The install step installs the minimum below the next major version
    When I read the "Install pytest-gremlins" step
    Then it runs the "install-pytest-gremlins.sh" script
    When the install script runs with a stub pip
    Then pip is asked for the minimum with an upper bound at the next major version

  Scenario: Every report field the scripts read is mapped to the release that first writes it
    Then every report field the scripts read is mapped to a first release

  Scenario: The summary fields the eligibility check requires are the ones the contract map marks required
    Then the summary fields the eligibility check requires are the ones the contract map marks required

  Scenario: Every contract map entry is read by a script or describes a behavior
    Then every contract map entry is read by a script or describes a behavior

  Scenario: The minimum is the newest first release among the required fields and behaviors
    Then the minimum is the newest first release among the required report fields and behaviors

  Scenario: No required report field is waiting on an unreleased pytest-gremlins
    Then no required report field is unreleased

  Scenario: The parse step names the minimum when it explains a missing report
    Given a repository whose ratchet file `.gremlins-score` holds 80
    And no gremlins report exists
    When the action parses the report and ratchets
    Then the log has an error naming the minimum pytest-gremlins version

  Scenario: The documents cite the minimum and the next major version
    Then every minimum version the README, CLAUDE.md and CONTRIBUTING.md cite is the minimum
    And every upper bound the README, CLAUDE.md and CONTRIBUTING.md cite is the next major version

  Scenario: The installed version is checked when the install is skipped
    When I read the "Check the installed pytest-gremlins version" step
    Then its condition includes "inputs.skip-install == 'true'"
    And it runs the "check-installed-version.sh" script
    And its environment maps "INPUT_COMMAND_PREFIX" to "inputs.command-prefix"
    And it runs before the "Run mutation testing" step

  Scenario Outline: A version below the minimum fails the check and is named in the error
    Given pytest-gremlins "<installed>" is installed where the command prefix runs
    When the installed version check runs
    Then the installed version check fails
    And the log has an error naming the installed version

    Examples:
      | installed |
      | 1.4.0     |
      | 1.5.0     |
      | 1.5.1     |
      | 1.13.2    |
      | 1.14.0b0  |

  Scenario Outline: A version at the minimum or above passes the check without a warning
    Given pytest-gremlins "<installed>" is installed where the command prefix runs
    When the installed version check runs
    Then the installed version check passes
    And the log has no warning

    Examples:
      | installed    |
      | 1.14.0       |
      | 1.14.0.post1 |
      | 1.16.1       |

  Scenario: A passing check prints the version it found as plain text
    Given pytest-gremlins "1.16.1" is installed where the command prefix runs
    When the installed version check runs
    Then the installed version check passes
    And the log has a plain line naming "pytest-gremlins 1.16.1"

  Scenario Outline: A version at the next major version or above passes with a warning that it is untested
    Given pytest-gremlins "<installed>" is installed where the command prefix runs
    When the installed version check runs
    Then the installed version check passes
    And the log has a warning naming "<installed>"
    And the log has a warning naming "not been tested"

    Examples:
      | installed |
      | 2.0.0     |
      | 3.1.4     |

  Scenario Outline: A version string pip cannot have produced is reported as a workflow error
    Given pytest-gremlins "<installed>" is installed where the command prefix runs
    When the installed version check runs
    Then the installed version check exits with status 2
    And the log has an error naming "<installed>"
    And the log has an error naming "not a valid version"

    Examples:
      | installed  |
      | garbage    |
      | 1.14.0-foo |

  Scenario: A Python without the packaging module is reported as a workflow error
    Given pytest-gremlins "1.14.0" is installed where the command prefix runs without the packaging module
    When the installed version check runs
    Then the installed version check exits with status 2
    And the log has an error naming "packaging"

  Scenario: The version checker run without its arguments prints its usage and exits with status 2
    When the version checker runs with no arguments
    Then the installed version check exits with status 2
    And the log says "usage: compare_installed_version.py"

  Scenario: An older version is reported with the installed and the required version
    Given pytest-gremlins "1.4.0" is installed where the command prefix runs
    When the installed version check runs
    Then the log has an error naming "1.4.0"
    And the log has an error naming the minimum pytest-gremlins version
    And the log has an error naming "skip-install"

  Scenario: A missing pytest-gremlins is reported with the required version and the interpreter
    Given pytest-gremlins is not installed where the command prefix runs
    When the installed version check runs
    Then the installed version check fails
    And the log has an error naming "not installed"
    And the log has an error naming the minimum pytest-gremlins version
    And the log has an error naming the interpreter that ran the check

  Scenario: A missing pytest-gremlins behind a command prefix does not suggest skip-install false
    Given pytest-gremlins is not installed where the command prefix runs
    When the installed version check runs
    Then the log does not say "skip-install to false"

  Scenario: A missing pytest-gremlins with no command prefix suggests skip-install false
    Given no command prefix is set and the python on PATH has no pytest-gremlins
    When the installed version check runs
    Then the installed version check fails
    And the log has an error naming "skip-install to false"

  Scenario: A command prefix that cannot be run is reported with the prefix
    Given the command prefix exits with status 127
    When the installed version check runs
    Then the installed version check exits with status 127
    And the log has an error naming "command-prefix"
    And the log has an error naming "127"

  Scenario: A two-word command prefix is passed to the version check intact
    Given pytest-gremlins "1.14.0" is installed where a two-word command prefix runs
    When the installed version check runs
    Then the installed version check passes

  Scenario: With no command prefix the python on PATH is the one that is checked
    Given no command prefix is set and the python on PATH has pytest-gremlins "1.16.1" installed
    When the installed version check runs
    Then the installed version check passes
    And the log has a plain line naming "pytest-gremlins 1.16.1"

  Scenario: A failed pip install is reported as a workflow error naming the requirement
    When the install script runs with a stub pip that fails
    Then the install script fails
    And the log has an error naming the pip requirement

  Scenario Outline: A command prefix that exits with a status the checker also uses is still explained
    Given the command prefix exits with status <status>
    When the installed version check runs
    Then the installed version check exits with status <status>
    And the log has an error naming "command-prefix"

    Examples:
      | status |
      | 1      |
      | 2      |

  Scenario: A multi-line command prefix cannot start a workflow command of its own
    Given the command prefix is a missing program followed by a line that starts a workflow command
    When the installed version check runs
    Then no line of the log starts a workflow command other than error and warning

  Scenario: With no command prefix the error does not blame an empty command-prefix
    Given no command prefix is set and there is no python on PATH
    When the installed version check runs
    Then the installed version check exits with status 127
    And the log has an error naming "python exited with status 127 (is python on PATH?)"
    And no error line names an empty command-prefix
