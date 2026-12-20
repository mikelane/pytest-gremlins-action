"""Step definitions that check how action.yml caches and installs pytest-gremlins.

action.yml is read as text and split into steps, so these scenarios need no YAML parser
and no GitHub Actions runtime.
"""
import os
import re

from _helpers import CACHE_DIR_NAME, plugin_cache_dir_name
from behave import given, then, when
from behave.runner import Context

_ACTION_YML_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    'action.yml',
)
_STEP_START = re.compile(r'^    - name: (?P<name>.+)$', re.MULTILINE)
_RESTORE_STEP = 'Restore gremlins cache'
_USES_LINE = re.compile(r'^\s*(?:- )?uses:\s*(?P<reference>\S+)', re.MULTILINE)
_FULL_COMMIT_SHA_REFERENCE = re.compile(r'^[^@\s]+@[0-9a-f]{40}$')
_RELEASE_COMMENT = re.compile(r'#\s*(?P<release>v\d+\.\d+\.\d+)\s*$')


def _read_steps_by_name() -> dict[str, str]:
    """Split action.yml into a mapping of step name to that step's raw text."""
    with open(_ACTION_YML_PATH, encoding='utf-8') as action_file:
        text = action_file.read()
    starts = list(_STEP_START.finditer(text))
    steps = {}
    for index, start in enumerate(starts):
        end = starts[index + 1].start() if index + 1 < len(starts) else len(text)
        steps[start.group('name').strip()] = text[start.start():end]
    return steps


def _step_names_in_order() -> list[str]:
    """Return the step names in action.yml in the order they run."""
    with open(_ACTION_YML_PATH, encoding='utf-8') as action_file:
        return [name.strip() for name in _STEP_START.findall(action_file.read())]


def _unpinned_uses_references(workflow_text: str) -> list[str]:
    """Return every remote ``uses:`` reference in the text that is not a full commit SHA."""
    references = [match.group('reference') for match in _USES_LINE.finditer(workflow_text)]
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
    written_by_plugin = plugin_cache_dir_name(context.fixture_src, context.tmpdir)
    assert cached_path == written_by_plugin, (
        f'{context.step_name!r} caches {cached_path!r}, but the plugin writes {written_by_plugin!r}'
    )


@then('the cache directory name the scenarios expect is the one pytest-gremlins creates')
def step_expected_name_is_plugin_name(context: Context) -> None:
    written_by_plugin = plugin_cache_dir_name(context.fixture_src, context.tmpdir)
    assert CACHE_DIR_NAME == written_by_plugin, (
        f'scenarios expect {CACHE_DIR_NAME!r}, but the plugin writes {written_by_plugin!r}'
    )


@then('it installs "{requirement}"')
def step_installs(context: Context, requirement: str) -> None:
    run_command = _step_field_value(context.step_text, 'run')
    assert f'"{requirement}"' in run_command, (
        f'{context.step_name!r} run command {run_command!r} does not install {requirement!r}'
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
    return value.split()[0] if value else ''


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
    with open(_ACTION_YML_PATH, encoding='utf-8') as action_file:
        unpinned = _unpinned_uses_references(action_file.read())
    assert not unpinned, f'action.yml has uses references not pinned to a full commit SHA: {unpinned}'


@given('the workflow text "{text}"')
def step_workflow_text(context: Context, text: str) -> None:
    context.workflow_text = text


@then('{count:d} unpinned uses reference is found')
def step_unpinned_count(context: Context, count: int) -> None:
    unpinned = _unpinned_uses_references(context.workflow_text)
    assert len(unpinned) == count, f'expected {count} unpinned references in {context.workflow_text!r}, found {unpinned}'


@then("its key is the restore step's cache-primary-key output")
def step_key_from_restore(context: Context) -> None:
    restore_id = _step_field_value(context.action_steps[_RESTORE_STEP], 'id')
    assert restore_id, f'{_RESTORE_STEP!r} has no id to read an output from'
    expected = f'${{{{ steps.{restore_id}.outputs.cache-primary-key }}}}'
    assert _step_field_value(context.step_text, 'key') == expected, (
        f"key {_step_field_value(context.step_text, 'key')!r} is not {expected!r}"
    )
