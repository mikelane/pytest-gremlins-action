"""Step definitions for the deprecated-input scenarios.

scripts/warn-deprecated-inputs.sh is run directly with the input passed in its environment variable,
the way the action.yml step passes it, and its stdout is inspected for workflow commands.
"""
import re
import subprocess

from _helpers import ACTION_YML, REPO_ROOT, SCRIPTS_DIR, subprocess_env
from behave import then, when
from behave.runner import Context

_SCRIPT = SCRIPTS_DIR / 'warn-deprecated-inputs.sh'
_ESCAPE_HELPER = SCRIPTS_DIR / 'escape-workflow-command-data.sh'
_README = REPO_ROOT / 'README.md'
_WARNING_PREFIX = '::warning::'


def _read_action_text() -> str:
    return ACTION_YML.read_text(encoding='utf-8')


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


def _run_deprecation_check(context: Context, python_version: str | None) -> None:
    env = subprocess_env() if python_version is None else subprocess_env(INPUT_PYTHON_VERSION=python_version)
    context.completed = subprocess.run(
        ['bash', str(_SCRIPT)], cwd=context.tmpdir, capture_output=True, text=True, env=env, check=False,
    )
    context.log = context.completed.stdout + context.completed.stderr
    context.warnings = [line for line in context.completed.stdout.splitlines() if line.startswith(_WARNING_PREFIX)]


@when('the deprecation check runs with python-version set to the default declared in action.yml')
def step_check_with_default(context: Context) -> None:
    _run_deprecation_check(context, _declared_field(_input_block('python-version'), 'default'))


@when('the deprecation check runs with python-version set to an empty string')
def step_check_with_empty_value(context: Context) -> None:
    _run_deprecation_check(context, '')


@when('the deprecation check runs with python-version unset')
def step_check_with_unset_variable(context: Context) -> None:
    _run_deprecation_check(context, None)


@when('the deprecation check runs with python-version set to "{value}"')
def step_check_with_value(context: Context, value: str) -> None:
    _run_deprecation_check(context, value)


@when('the deprecation check runs with a python-version of "{value}" followed by a line "{line}"')
def step_check_with_multiline_value(context: Context, value: str, line: str) -> None:
    _run_deprecation_check(context, f'{value}\n{line}')


@then('the declared default of the "{input_name}" input is empty')
def step_declared_default_empty(context: Context, input_name: str) -> None:
    default = _declared_field(_input_block(input_name), 'default')
    assert default == '', f'the default of {input_name!r} is {default!r}, not empty'


@then('the description says the input will be removed in v2')
def step_description_removal(context: Context) -> None:
    assert 'will be removed in v2' in context.description, (
        f'description {context.description!r} does not say the input will be removed in v2'
    )


@then('the log has exactly one workflow command')
def step_one_workflow_command(context: Context) -> None:
    commands = [line for line in context.log.splitlines() if line.startswith('::')]
    assert len(commands) == 1, f'expected one workflow command, got {commands}'


@then('no line of the log starts with "{prefix}"')
def step_no_line_starts_with(context: Context, prefix: str) -> None:
    offending = [line for line in context.log.splitlines() if line.startswith(prefix)]
    assert not offending, f'lines start with {prefix!r}: {offending}'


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
    assert 'removed in v2' in rows[0], f'README python-version row {rows} does not say it will be removed in v2'


@when('the escaping helper runs under "{shell}" on text with a percent sign and a line break')
def step_escape_under_shell(context: Context, shell: str) -> None:
    completed = subprocess.run(
        [shell, '-c', 'source "$1"; escape_workflow_command_data $\'a%b\\r\\nc\'', 'x', str(_ESCAPE_HELPER)],
        capture_output=True, text=True, check=False,
    )
    context.escaped = completed.stdout


@then('the escaped text is "{expected}"')
def step_escaped_text(context: Context, expected: str) -> None:
    assert context.escaped == expected, f'got {context.escaped!r}'
