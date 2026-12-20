"""Step definitions that check how action.yml caches and installs pytest-gremlins.

action.yml is read as text and split into steps, so these scenarios need no YAML parser
and no GitHub Actions runtime.
"""
import re

from _helpers import ACTION_YML, CACHE_DIR_NAME, plugin_cache_dir_name
from behave import given, then, when
from behave.runner import Context

_STEP_START = re.compile(r'^    - name: (?P<name>.+)$', re.MULTILINE)
_RESTORE_STEP = 'Restore gremlins cache'
_USES_LINE = re.compile(r'^\s*(?:- )?uses:\s*(?P<reference>\S+)', re.MULTILINE)
_FULL_COMMIT_SHA_REFERENCE = re.compile(r'^[^@\s]+@[0-9a-f]{40}$')
_RELEASE_COMMENT = re.compile(r'#\s*(?P<release>v\d+\.\d+\.\d+)\s*$')


def _read_steps_by_name() -> dict[str, str]:
    """Split action.yml into a mapping of step name to that step's raw text."""
    text = ACTION_YML.read_text(encoding='utf-8')
    starts = list(_STEP_START.finditer(text))
    steps = {}
    for index, start in enumerate(starts):
        end = starts[index + 1].start() if index + 1 < len(starts) else len(text)
        steps[start.group('name').strip()] = text[start.start():end]
    return steps


def _step_names_in_order() -> list[str]:
    """Return the step names in action.yml in the order they run."""
    return [name.strip() for name in _STEP_START.findall(ACTION_YML.read_text(encoding='utf-8'))]


def _unquoted(value: str) -> str:
    """Return the value without the single or double quotes YAML allows around it."""
    return value.strip('\'"')


def _unpinned_uses_references(workflow_text: str) -> list[str]:
    """Return every remote ``uses:`` reference in the text that is not a full commit SHA."""
    references = [_unquoted(match.group('reference')) for match in _USES_LINE.finditer(workflow_text)]
    remote_references = [reference for reference in references if not reference.startswith('./')]
    return [reference for reference in remote_references if not _FULL_COMMIT_SHA_REFERENCE.match(reference)]


def _step_field_value(step_text: str, field_name: str) -> str:
    """Return the value of a YAML field within a step's text, or '' when it is absent."""
    match = re.search(rf'^\s+(?:- )?{re.escape(field_name)}: (?P<value>.+)$', step_text, re.MULTILINE)
    return match.group('value').strip() if match else ''


@given('the action definition in action.yml')
def step_action_definition(context: Context) -> None:
    context.action_steps = _read_steps_by_name()


@when('I read the "{step_name}" step')
def step_read_step(context: Context, step_name: str) -> None:
    assert step_name in context.action_steps, (
        f'action.yml has no step named {step_name!r}; steps are {sorted(context.action_steps)}'
    )
    context.step_name = step_name
    context.step_text = context.action_steps[step_name]


@then('its cached path is the directory pytest-gremlins writes its cache to')
def step_cached_path(context: Context) -> None:
    cached_path = _step_field_value(context.step_text, 'path').strip('\'"').rstrip('/')
    written_by_plugin = plugin_cache_dir_name()
    assert cached_path == written_by_plugin, (
        f'{context.step_name!r} caches {cached_path!r}, but the plugin writes {written_by_plugin!r}'
    )


@then('the cache directory name the scenarios expect is the one pytest-gremlins creates')
def step_expected_name_is_plugin_name(context: Context) -> None:
    written_by_plugin = plugin_cache_dir_name()
    assert CACHE_DIR_NAME == written_by_plugin, (
        f'scenarios expect {CACHE_DIR_NAME!r}, but the plugin writes {written_by_plugin!r}'
    )


@then('its key hashes files with hashFiles')
def step_key_uses_hashfiles(context: Context) -> None:
    key = _step_field_value(context.step_text, 'key')
    assert 'hashFiles(' in key, f'key {key!r} does not call hashFiles'


@then('its key hashes "{pattern}"')
def step_key_hashes_pattern(context: Context, pattern: str) -> None:
    assert f"'{pattern}'" in _step_field_value(context.step_text, 'key'), (
        f"key {_step_field_value(context.step_text, 'key')!r} does not hash {pattern!r}"
    )


@then('its key does not use the commit SHA')
def step_key_without_sha(context: Context) -> None:
    key = _step_field_value(context.step_text, 'key')
    assert 'github.sha' not in key, f'key {key!r} uses the commit SHA'


@then('it has a restore-keys prefix fallback')
def step_restore_keys(context: Context) -> None:
    assert re.search(r'^\s+restore-keys: \|\s*\n\s+gremlins-\s*$', context.step_text, re.MULTILINE), (
        f'{context.step_name!r} has no "gremlins-" restore-keys prefix:\n{context.step_text}'
    )


_ACTION_PATH_SCRIPTS = '${{ github.action_path }}/scripts/'


def _step_environment(step_text: str) -> dict[str, str]:
    """Return the name-to-value mapping of a step's env block, or an empty mapping when it has none."""
    block = re.search(r'^      env:\n(?P<entries>(?:        .*\n?)+)', step_text, re.MULTILINE)
    entries = re.findall(r'^        (\w+): (.+)$', block.group('entries'), re.MULTILINE) if block else []
    return {name: value.strip() for name, value in entries}


@then('it runs the "{script}" script')
def step_runs_script(context: Context, script: str) -> None:
    run_command = _step_field_value(context.step_text, 'run')
    assert run_command == f'{_ACTION_PATH_SCRIPTS}{script}', (
        f'{context.step_name!r} runs {run_command!r}, not {_ACTION_PATH_SCRIPTS}{script}'
    )


@then('its environment maps "{variable}" to "{input_name}"')
def step_environment_maps(context: Context, variable: str, input_name: str) -> None:
    environment = _step_environment(context.step_text)
    expected = f'${{{{ {input_name} }}}}'
    assert environment.get(variable) == expected, (
        f'{context.step_name!r} maps {variable} to {environment.get(variable)!r}, not {expected!r}; '
        f'env is {environment}'
    )


@then('its condition includes "{expression}"')
def step_condition_includes(context: Context, expression: str) -> None:
    condition = _step_field_value(context.step_text, 'if')
    assert expression in condition, f'{context.step_name!r} condition {condition!r} lacks {expression!r}'


@then('it runs after the "{earlier_step}" step')
def step_runs_after(context: Context, earlier_step: str) -> None:
    step_names = _step_names_in_order()
    assert step_names.index(context.step_name) > step_names.index(earlier_step), (
        f'{context.step_name!r} does not run after {earlier_step!r}; order is {step_names}'
    )


@then('it runs before the "{later_step}" step')
def step_runs_before(context: Context, later_step: str) -> None:
    step_names = _step_names_in_order()
    assert step_names.index(context.step_name) < step_names.index(later_step), (
        f'{context.step_name!r} does not run before {later_step!r}; order is {step_names}'
    )


def _uses_reference(step_text: str) -> str:
    """Return the ``action@ref`` token of a step's uses field, without any trailing comment."""
    value = _step_field_value(step_text, 'uses')
    return _unquoted(value.split()[0]) if value else ''


@then('it uses the action "{action}"')
def step_uses(context: Context, action: str) -> None:
    used_action = _uses_reference(context.step_text).partition('@')[0]
    assert used_action == action, f'{context.step_name!r} uses {used_action!r}, not {action!r}'


@then('its reference is pinned to a full commit SHA')
def step_reference_pinned(context: Context) -> None:
    reference = _uses_reference(context.step_text)
    assert _FULL_COMMIT_SHA_REFERENCE.match(reference), (
        f'{context.step_name!r} uses {reference!r}, which is not pinned to a full 40-character commit SHA'
    )


@then('its reference names a {major} release in a trailing comment')
def step_reference_names_release(context: Context, major: str) -> None:
    comment = _RELEASE_COMMENT.search(_step_field_value(context.step_text, 'uses'))
    assert comment and comment.group('release').startswith(f'{major}.'), (
        f'{context.step_name!r} has no trailing "# {major}.x.y" comment on its uses line'
    )


@then('no uses reference in action.yml is unpinned')
def step_no_unpinned_references(context: Context) -> None:
    unpinned = _unpinned_uses_references(ACTION_YML.read_text(encoding='utf-8'))
    assert not unpinned, f'action.yml has uses references not pinned to a full commit SHA: {unpinned}'


@given('the workflow text "{text}"')
def step_workflow_text(context: Context, text: str) -> None:
    context.workflow_text = text


@then('the number of unpinned uses references found is {count:d}')
def step_unpinned_count(context: Context, count: int) -> None:
    unpinned = _unpinned_uses_references(context.workflow_text)
    assert len(unpinned) == count, (
        f'expected {count} unpinned references in {context.workflow_text!r}, found {unpinned}'
    )


@then("its key is the restore step's cache-primary-key output")
def step_key_from_restore(context: Context) -> None:
    restore_id = _step_field_value(context.action_steps[_RESTORE_STEP], 'id')
    assert restore_id, f'{_RESTORE_STEP!r} has no id to read an output from'
    expected = f'${{{{ steps.{restore_id}.outputs.cache-primary-key }}}}'
    assert _step_field_value(context.step_text, 'key') == expected, (
        f"key {_step_field_value(context.step_text, 'key')!r} is not {expected!r}"
    )
