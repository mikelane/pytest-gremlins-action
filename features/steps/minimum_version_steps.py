"""Step definitions for the minimum pytest-gremlins version scenarios.

scripts/pytest-gremlins-requirement.env holds the minimum. These steps tie it to the report fields the
scripts read (features/report_field_releases.json), run the install script against a stub pip, and run the
installed-version check through a fake command prefix whose Python sees a chosen pytest-gremlins version.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from behave import given, then, when
from behave.runner import Context
from packaging.version import Version

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = REPO_ROOT / 'scripts'
REQUIREMENT_FILE = SCRIPTS / 'pytest-gremlins-requirement.env'
FIELD_RELEASES_FILE = REPO_ROOT / 'features' / 'report_field_releases.json'
DOCUMENTS_CITING_MINIMUM = ('README.md', 'CLAUDE.md')

_CITED_VERSION = re.compile(r'(?:>=|>= |older than |< )(\d+\.\d+\.\d+)')
_SUMMARY_FIELD_PATTERNS = (
    r'\.summary\.(\w+)',
    r'\$s\.(\w+)',
    r'report_count "\$\{REPORT\}" (\w+)',
    r'has\("(\w+)"\)',
)
_SUMMARY_COUNTS_LIST = re.compile(r'\[((?:"\w+",?\s*)+)\] as \$counts')
_RESULT_FIELD_PATTERNS = (r'\\\(\.(\w+)\s*\|', r'select\(\.(\w+) ==')


def read_requirement() -> dict[str, str]:
    """Return the assignments in the requirement file as a name-to-value mapping."""
    assignments = re.findall(r'^(\w+)=(\S+)$', REQUIREMENT_FILE.read_text(encoding='utf-8'), re.MULTILINE)
    return dict(assignments)


def _minimum() -> str:
    return read_requirement()['PYTEST_GREMLINS_MINIMUM']


def _script_texts() -> dict[Path, str]:
    return {path: path.read_text(encoding='utf-8') for path in sorted(SCRIPTS.glob('*.sh'))}


def _fields_read_by_scripts() -> set[str]:
    fields = set()
    for path, text in _script_texts().items():
        for pattern in _SUMMARY_FIELD_PATTERNS:
            fields.update(f'summary.{name}' for name in re.findall(pattern, text))
        for counts in _SUMMARY_COUNTS_LIST.findall(text):
            fields.update(f'summary.{name}' for name in re.findall(r'\w+', counts))
        if path.name == 'pr-comment.sh':
            for pattern in _RESULT_FIELD_PATTERNS:
                fields.update(f'results.{name}' for name in re.findall(pattern, text))
    return fields


def _field_releases() -> dict[str, dict]:
    return json.loads(FIELD_RELEASES_FILE.read_text(encoding='utf-8'))


@then('no script or action.yml repeats the minimum version as a literal')
def step_minimum_written_once(context: Context) -> None:
    literal = re.compile(rf'(?<![\d.]){re.escape(_minimum())}(?![\d.])')
    files = [*SCRIPTS.glob('*.sh'), *SCRIPTS.glob('*.py'), REPO_ROOT / 'action.yml']
    repeats = [path.name for path in files if literal.search(path.read_text(encoding='utf-8'))]
    assert not repeats, f'{_minimum()} is written as a literal in {repeats}; read it from {REQUIREMENT_FILE.name}'


@then('it runs the "{script}" script')
def step_runs_script(context: Context, script: str) -> None:
    assert f'/scripts/{script}' in context.step_text, f'{context.step_name!r} does not run {script}:\n{context.step_text}'


_STUB_PIP = '''#!/usr/bin/env bash
printf '%s\\n' "$@" > "${PIP_CAPTURE}"
'''


@when('the install script runs with a stub pip')
def step_install_with_stub_pip(context: Context) -> None:
    bin_dir = Path(context.tmpdir) / 'bin'
    bin_dir.mkdir()
    pip = bin_dir / 'pip'
    pip.write_text(_STUB_PIP)
    pip.chmod(0o755)
    capture = Path(context.tmpdir) / 'pip-arguments'
    env = {**os.environ, 'PATH': f'{bin_dir}{os.pathsep}{os.environ["PATH"]}', 'PIP_CAPTURE': str(capture)}
    completed = subprocess.run(
        ['bash', str(SCRIPTS / 'install-pytest-gremlins.sh')], cwd=context.tmpdir,
        capture_output=True, text=True, env=env, check=False,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    context.pip_arguments = capture.read_text(encoding='utf-8').splitlines()


@then('pip is asked for the minimum with an upper bound at the next major version')
def step_pip_requirement(context: Context) -> None:
    requirement = read_requirement()
    expected = f'pytest-gremlins>={requirement["PYTEST_GREMLINS_MINIMUM"]},<{requirement["PYTEST_GREMLINS_NEXT_MAJOR"]}'
    assert context.pip_arguments == ['install', expected], f'pip was called with {context.pip_arguments}'


@then('every report field the scripts read is mapped to a first release')
def step_fields_mapped(context: Context) -> None:
    fields_read = _fields_read_by_scripts()
    assert {'summary.zapped', 'summary.percentage', 'results.status'} <= fields_read, (
        f'the field extraction no longer finds the fields the scripts read: {sorted(fields_read)}'
    )
    unmapped = sorted(fields_read - set(_field_releases()))
    assert not unmapped, (
        f'the scripts read {unmapped}, which {FIELD_RELEASES_FILE.name} does not map to a first release; '
        f'find the first pytest-gremlins release that writes each and add it'
    )


@then('the minimum is the newest first release among the required report fields and behaviors')
def step_minimum_matches_required_fields(context: Context) -> None:
    required = {name: Version(entry['first_release']) for name, entry in _field_releases().items()
                if entry['required'] and entry['first_release']}
    newest = max(required.values())
    assert Version(_minimum()) == newest, (
        f'the minimum is {_minimum()}, but the newest first release among required fields and behaviors is {newest}: {required}'
    )


@then('no required report field is unreleased')
def step_no_unreleased_required_field(context: Context) -> None:
    unreleased = sorted(name for name, entry in _field_releases().items() if entry['required'] and not entry['first_release'])
    assert not unreleased, f'required fields no released pytest-gremlins writes: {unreleased}'


@then('every minimum version the README and CLAUDE.md cite is the minimum')
def step_documents_cite_minimum(context: Context) -> None:
    wrong = {}
    for name in DOCUMENTS_CITING_MINIMUM:
        cited = _CITED_VERSION.findall((REPO_ROOT / name).read_text(encoding='utf-8'))
        assert cited, f'{name} cites no minimum version'
        wrong[name] = [version for version in cited if version != _minimum()]
    assert not any(wrong.values()), f'documents cite a version other than {_minimum()}: {wrong}'


@then('the log has an error naming the minimum pytest-gremlins version')
def step_log_names_minimum(context: Context) -> None:
    errors = [line for line in context.log.splitlines() if line.startswith('::error::')]
    assert any(_minimum() in error for error in errors), f'no ::error:: line names {_minimum()}:\n{context.log}'


_PREFIX_WITH_VERSION = '''#!/usr/bin/env bash
shift
PYTHONPATH="{site}" exec "{python}" "$@"
'''
_PREFIX_WITHOUT_SITE_PACKAGES = '''#!/usr/bin/env bash
shift
exec "{python}" -S "$@"
'''


def _write_prefix(context: Context, text: str) -> None:
    prefix = Path(context.tmpdir) / 'prefix'
    prefix.write_text(text)
    prefix.chmod(0o755)
    context.command_prefix = str(prefix)


@given('pytest-gremlins "{version}" is installed where the command prefix runs')
def step_installed_version(context: Context, version: str) -> None:
    site = Path(context.tmpdir) / 'fake-site'
    metadata = site / f'pytest_gremlins-{version}.dist-info'
    metadata.mkdir(parents=True)
    (metadata / 'METADATA').write_text(f'Metadata-Version: 2.1\nName: pytest-gremlins\nVersion: {version}\n')
    _write_prefix(context, _PREFIX_WITH_VERSION.format(site=site, python=sys.executable))


@given('pytest-gremlins is not installed where the command prefix runs')
def step_not_installed(context: Context) -> None:
    _write_prefix(context, _PREFIX_WITHOUT_SITE_PACKAGES.format(python=sys.executable))


@when('the installed version check runs')
def step_run_version_check(context: Context) -> None:
    env = {**os.environ, 'INPUT_COMMAND_PREFIX': context.command_prefix}
    context.completed = subprocess.run(
        ['bash', str(SCRIPTS / 'check-installed-version.sh')], cwd=context.tmpdir,
        capture_output=True, text=True, env=env, check=False,
    )
    context.log = context.completed.stdout + context.completed.stderr


@then('the installed version check {outcome}')
def step_version_check_outcome(context: Context, outcome: str) -> None:
    expected_exit_is_zero = {'passes': True, 'fails': False}[outcome]
    assert (context.completed.returncode == 0) == expected_exit_is_zero, (
        f'expected the check to pass={expected_exit_is_zero}, exit {context.completed.returncode}:\n{context.log}'
    )
