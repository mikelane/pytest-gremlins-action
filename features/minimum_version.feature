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

  Scenario Outline: The installed version is compared with the minimum in the environment the command runs in
    Given pytest-gremlins "<installed>" is installed where the command prefix runs
    When the installed version check runs
    Then the installed version check <outcome>

    Examples:
      | installed | outcome   |
      | 1.4.0     | fails     |
      | 1.5.0     | fails     |
            | 1.5.1     | fails     |
      | 1.13.2    | fails     |
      | 1.14.0b0  | fails     |
      | 1.14.0    | passes    |
      | 1.14.0.post1 | passes |
      | 1.16.1    | passes    |
      | 2.0.0     | passes    |

  Scenario: An older version is reported with the installed and the required version
    Given pytest-gremlins "1.4.0" is installed where the command prefix runs
    When the installed version check runs
    Then the log has an error naming "1.4.0"
    And the log has an error naming the minimum pytest-gremlins version
    And the log has an error naming "skip-install"

  Scenario: A missing pytest-gremlins is reported with the required version
    Given pytest-gremlins is not installed where the command prefix runs
    When the installed version check runs
    Then the installed version check fails
    And the log has an error naming "not installed"
    And the log has an error naming the minimum pytest-gremlins version
