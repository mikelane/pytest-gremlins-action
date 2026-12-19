Feature: The action caches the directory pytest-gremlins writes and pins a compatible plugin version

  Background:
    Given the action definition in action.yml

  Scenario: The restore step caches the plugin's cache directory
    When I read the "Restore gremlins cache" step
    Then its cached path is the directory pytest-gremlins writes its cache to

  Scenario: The save step caches the plugin's cache directory
    When I read the "Save gremlins cache" step
    Then its cached path is the directory pytest-gremlins writes its cache to

  Scenario: The install requirement has an upper bound below the next major version
    When I read the "Install pytest-gremlins" step
    Then it installs "pytest-gremlins>=1.5.1,<2"

  Scenario: The cache key is built from source, test and project files
    When I read the "Restore gremlins cache" step
    Then its key hashes files with hashFiles
    And its key hashes "pyproject.toml"
    And its key does not use the commit SHA

  Scenario: A changed file still gets a warm cache
    When I read the "Restore gremlins cache" step
    Then it has a restore-keys prefix fallback

  Scenario: The cache is saved even when the score check fails
    When I read the "Save gremlins cache" step
    Then its condition includes "always()"
    And its condition includes "inputs.cache == 'true'"
    And it runs after the "Ratchet check" step

  Scenario: The save step uses the key the restore step computed
    When I read the "Save gremlins cache" step
    Then its key is the restore step's cache-primary-key output

  Scenario: The restore step still honours the cache input
    When I read the "Restore gremlins cache" step
    Then its condition includes "inputs.cache == 'true'"

  Scenario: The restore step uses actions/cache/restore@v4
    When I read the "Restore gremlins cache" step
    Then it uses "actions/cache/restore@v4"

  Scenario: The save step uses actions/cache/save@v4
    When I read the "Save gremlins cache" step
    Then it uses "actions/cache/save@v4"

  Scenario: The restore step runs before the mutation run
    When I read the "Restore gremlins cache" step
    Then it runs before the "Run mutation testing" step
