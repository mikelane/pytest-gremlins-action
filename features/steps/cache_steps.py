"""Step definitions that check how action.yml caches and installs pytest-gremlins.

action.yml is read as text and split into steps, so these scenarios need no YAML parser
and no GitHub Actions runtime.
"""
import os
import re

from _helpers import _CACHE_DIR_NAME
from behave import given, then, when
from behave.runner import Context

_ACTION_YML_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    'action.yml',
)
_STEP_START = re.compile(r'^    - name: (?P<name>.+)$', re.MULTILINE)
_RESTORE_STEP = 'Restore gremlins cache'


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
    assert cached_path == _CACHE_DIR_NAME, (
        f'{context.step_name!r} caches {cached_path!r}, but the plugin writes {_CACHE_DIR_NAME!r}'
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


@then('it uses "{action}"')
def step_uses(context: Context, action: str) -> None:
    used = _step_field_value(context.step_text, 'uses')
    assert used == action, f'{context.step_name!r} uses {used!r}, not {action!r}'


@then("its key is the restore step's cache-primary-key output")
def step_key_from_restore(context: Context) -> None:
    restore_id = _step_field_value(context.action_steps[_RESTORE_STEP], 'id')
    assert restore_id, f'{_RESTORE_STEP!r} has no id to read an output from'
    expected = f'${{{{ steps.{restore_id}.outputs.cache-primary-key }}}}'
    assert _step_field_value(context.step_text, 'key') == expected, (
        f"key {_step_field_value(context.step_text, 'key')!r} is not {expected!r}"
    )
