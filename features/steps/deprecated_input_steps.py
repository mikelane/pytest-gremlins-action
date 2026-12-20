"""Step definitions for the deprecated-input scenarios.

scripts/warn-deprecated-inputs.sh is run directly with the input passed in its environment variable,
the way the action.yml step passes it, and its stdout is inspected for workflow commands.
"""
import os
import re
import subprocess
from pathlib import Path

from behave import then, when
from behave.runner import Context

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT = _REPO_ROOT / 'scripts' / 'warn-deprecated-inputs.sh'
_README = _REPO_ROOT / 'README.md'
_WARNING_PREFIX = '::warning::'


def _read_action_text() -> str:
    return (_REPO_ROOT / 'action.yml').read_text(encoding='utf-8')


def _input_block(input_name: str) -> str:
    """Return the text of one input's block in action.yml's inputs section."""
    match = re.search(rf'^  {re.escape(input_name)}:\n(?P<block>(?:    .*\n)+)', _read_action_text(), re.MULTILINE)
    assert match, f'action.yml declares no input named {input_name!r}'
    return match.group('block')


def _declared_field(block: str, field_name: str) -> str:
    match = re.search(rf"^    {field_name}: '(?P<value>.*)'$", block, re.MULTILINE)
    assert match, f'input has no {field_name!r} field:\n{block}'
    return match.group('value')


@when('I read the description of the "{input_name}" input')
def step_read_input_description(context: Context, input_name: str) -> None:
    context.description = _declared_field(_input_block(input_name), 'description')


@then('the description says the input is deprecated')
def step_description_deprecated(context: Context) -> None:
    assert 'deprecated' in context.description.lower(), f'description {context.description!r} lacks "deprecated"'


@then('the description says the action does not use it')
def step_description_unused(context: Context) -> None:
    assert 'does nothing' in context.description.lower(), (
        f'description {context.description!r} does not say the input does nothing'
    )


def _run_deprecation_check(context: Context, python_version: str) -> None:
    env = {**os.environ, 'INPUT_PYTHON_VERSION': python_version}
    context.completed = subprocess.run(
        ['bash', str(_SCRIPT)], cwd=context.tmpdir, capture_output=True, text=True, env=env, check=False,
    )
    context.warnings = [line for line in context.completed.stdout.splitlines() if line.startswith(_WARNING_PREFIX)]


@when('the deprecation check runs with python-version set to the default declared in action.yml')
def step_check_with_default(context: Context) -> None:
    _run_deprecation_check(context, _declared_field(_input_block('python-version'), 'default'))


@when('the deprecation check runs with python-version unset')
def step_check_with_empty_value(context: Context) -> None:
    _run_deprecation_check(context, '')


@when('the deprecation check runs with python-version set to "{value}"')
def step_check_with_value(context: Context, value: str) -> None:
    _run_deprecation_check(context, value)


@then('the check succeeds')
def step_check_succeeds(context: Context) -> None:
    assert context.completed.returncode == 0, (
        f'exit {context.completed.returncode}\n{context.completed.stdout}{context.completed.stderr}'
    )


@then('the log has no warning')
def step_no_warning(context: Context) -> None:
    assert not context.warnings, f'expected no warning, got {context.warnings}'


@then('the log has a warning naming "{text}"')
def step_warning_names(context: Context, text: str) -> None:
    assert any(text in warning for warning in context.warnings), (
        f'no warning names {text!r}; warnings: {context.warnings}'
    )


@then('the README marks the python-version input as deprecated')
def step_readme_deprecated(context: Context) -> None:
    rows = [line for line in _README.read_text(encoding='utf-8').splitlines() if line.startswith('| `python-version`')]
    assert rows and 'deprecated' in rows[0].lower(), f'README python-version row {rows} does not say deprecated'
