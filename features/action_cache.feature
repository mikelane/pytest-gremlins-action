Feature: The action caches the directory pytest-gremlins writes and pins a compatible plugin version

  Background:
    Given the action definition in action.yml

  Scenario: The restore step caches the plugin's cache directory
    When I read the "Restore gremlins cache" step
    Then its cached path is the directory pytest-gremlins writes its cache to

  Scenario: The save step caches the plugin's cache directory
    When I read the "Save gremlins cache" step
    Then its cached path is the directory pytest-gremlins writes its cache to

  Scenario: The directory name the scenarios expect is the one the plugin creates
    Then the cache directory name the scenarios expect is the one pytest-gremlins creates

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

  Scenario: The restore step uses actions/cache/restore pinned to a commit
    When I read the "Restore gremlins cache" step
    Then it uses the action "actions/cache/restore"
    And its reference is pinned to a full commit SHA
    And its reference names a v4 release in a trailing comment

  Scenario: The save step uses actions/cache/save pinned to a commit
    When I read the "Save gremlins cache" step
    Then it uses the action "actions/cache/save"
    And its reference is pinned to a full commit SHA
    And its reference names a v4 release in a trailing comment

  Scenario: Every uses reference in action.yml is pinned to a full commit SHA
    Then no uses reference in action.yml is unpinned

  Scenario Outline: A uses reference counts as pinned only when it is a full 40-character commit SHA
    Given the workflow text "<text>"
    Then the number of unpinned uses references found is <count>

    Examples:
      | text                                                                    | count |
      | - uses: actions/cache/save@v4                                           | 1     |
      | - uses: actions/cache/save@v4.3.0                                       | 1     |
      | - uses: actions/cache/save@main                                         | 1     |
      | - uses: actions/cache/save@0057852                                      | 1     |
      | - uses: actions/cache/save@0057852bfaa89a56745cba8c7296529d2fc3983      | 1     |
      | - uses: actions/cache/save@0057852bfaa89a56745cba8c7296529d2fc398300    | 1     |
      | - uses: actions/cache/save@0057852BFAA89A56745CBA8C7296529D2FC39830     | 1     |
      | - uses: actions/cache/save                                              | 1     |
      | - uses: actions/cache/save@0057852bfaa89a56745cba8c7296529d2fc39830     | 0     |
      | - uses: actions/cache/save@0057852bfaa89a56745cba8c7296529d2fc39830 # v4.3.0 | 0     |
      | uses: ./                                                                | 0     |
      | uses: './local-action'                                                  | 0     |
      | uses: 'actions/cache@0057852bfaa89a56745cba8c7296529d2fc39830'          | 0     |
      | uses: 'actions/cache@v4'                                                | 1     |
      | - run: echo uses actions/cache@v4                                       | 0     |

  Scenario: The restore step runs before the mutation run
    When I read the "Restore gremlins cache" step
    Then it runs before the "Run mutation testing" step
