"""Step definitions that check how action.yml caches and installs pytest-gremlins.

action.yml is read as text and split into steps, so these scenarios need no YAML parser
and no GitHub Actions runtime.
"""
import os
import re

from behave import given, then, when

from _helpers import _CACHE_DIR_NAME

_ACTION_YML = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    'action.yml',
)
_STEP_START = re.compile(r'^    - name: (?P<name>.+)$', re.MULTILINE)
_RESTORE_STEP = 'Restore gremlins cache'


def _read_steps():
    with open(_ACTION_YML, encoding='utf-8') as action_file:
        text = action_file.read()
    starts = list(_STEP_START.finditer(text))
    steps = {}
    for index, start in enumerate(starts):
        end = starts[index + 1].start() if index + 1 < len(starts) else len(text)
        steps[start.group('name').strip()] = text[start.start():end]
    return steps


def _step_names_in_order():
    with open(_ACTION_YML, encoding='utf-8') as action_file:
        return [name.strip() for name in _STEP_START.findall(action_file.read())]


def _field(step_text, field_name):
    match = re.search(rf'^\s+(?:- )?{re.escape(field_name)}: (?P<value>.+)$', step_text, re.MULTILINE)
    return match.group('value').strip() if match else ''


@given('the action definition in action.yml')
def step_action_definition(context):
    context.action_steps = _read_steps()


@when('I read the "{step_name}" step')
def step_read_step(context, step_name):
    assert step_name in context.action_steps, (
        f'action.yml has no step named {step_name!r}; steps are {sorted(context.action_steps)}'
    )
    context.step_name = step_name
    context.step_text = context.action_steps[step_name]


@then("its cached path is the directory pytest-gremlins writes its cache to")
def step_cached_path(context):
    cached_path = _field(context.step_text, 'path').strip('\'"').rstrip('/')
    assert cached_path == _CACHE_DIR_NAME, (
        f'{context.step_name!r} caches {cached_path!r}, but the plugin writes {_CACHE_DIR_NAME!r}'
    )


@then('it installs "{requirement}"')
def step_installs(context, requirement):
    assert f'"{requirement}"' in context.step_text, (
        f'{context.step_name!r} does not install {requirement!r}:\n{context.step_text}'
    )


@then('its key hashes files with hashFiles')
def step_key_uses_hashfiles(context):
    assert 'hashFiles(' in _field(context.step_text, 'key')


@then('its key hashes "{pattern}"')
def step_key_hashes_pattern(context, pattern):
    assert f"'{pattern}'" in _field(context.step_text, 'key'), (
        f"key {_field(context.step_text, 'key')!r} does not hash {pattern!r}"
    )


@then('its key does not use the commit SHA')
def step_key_without_sha(context):
    assert 'github.sha' not in _field(context.step_text, 'key')


@then('it has a restore-keys prefix fallback')
def step_restore_keys(context):
    assert re.search(r'^\s+restore-keys: \|\s*\n\s+gremlins-\s*$', context.step_text, re.MULTILINE)


@then('its condition includes "{expression}"')
def step_condition_includes(context, expression):
    condition = _field(context.step_text, 'if')
    assert expression in condition, f'{context.step_name!r} condition {condition!r} lacks {expression!r}'


@then('it runs after the "{earlier_step}" step')
def step_runs_after(context, earlier_step):
    names = _step_names_in_order()
    assert names.index(context.step_name) > names.index(earlier_step)


@then('it runs before the "{later_step}" step')
def step_runs_before(context, later_step):
    names = _step_names_in_order()
    assert names.index(context.step_name) < names.index(later_step), (
        f'{context.step_name!r} does not run before {later_step!r}; order is {names}'
    )


@then('it uses "{action}"')
def step_uses(context, action):
    used = _field(context.step_text, 'uses')
    assert used == action, f'{context.step_name!r} uses {used!r}, not {action!r}'


@then("its key is the restore step's cache-primary-key output")
def step_key_from_restore(context):
    restore_id = _field(context.action_steps[_RESTORE_STEP], 'id')
    assert restore_id, f'{_RESTORE_STEP!r} has no id to read an output from'
    expected = f'${{{{ steps.{restore_id}.outputs.cache-primary-key }}}}'
    assert _field(context.step_text, 'key') == expected, (
        f"key {_field(context.step_text, 'key')!r} is not {expected!r}"
    )
