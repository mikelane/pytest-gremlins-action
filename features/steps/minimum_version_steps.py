"""Step definitions for the minimum pytest-gremlins version scenarios.

scripts/pytest-gremlins-requirement.sh holds the minimum. These steps tie it to the report fields the
scripts read (features/report_contract_releases.json), run the install script against a stub pip, and run the
installed-version check through a fake command prefix whose Python sees a chosen pytest-gremlins version.
"""
import functools
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import TypedDict

from _helpers import ACTION_YML, REPO_ROOT, SCRIPTS_DIR, subprocess_env
from behave import given, then, when
from behave.runner import Context
from packaging.version import Version

_REQUIREMENT_FILE = SCRIPTS_DIR / 'pytest-gremlins-requirement.sh'
_CONTRACT_RELEASES_FILE = REPO_ROOT / 'features' / 'report_contract_releases.json'
_DOCUMENTS_CITING_VERSIONS = ('README.md', 'CLAUDE.md', 'CONTRIBUTING.md')
_DOCUMENTS_THAT_MUST_CITE = ('README.md', 'CLAUDE.md')
_REQUIREMENT_LITERAL = re.compile(r'pytest-gremlins[<>=]+\d')

_CITED_VERSION = re.compile(
    r'(?:>=\s?|older than |< |at least |requires )(?P<after>\d+\.\d+\.\d+)|(?P<before>\d+\.\d+\.\d+) or newer'
)
_CITED_UPPER_BOUND = re.compile(r'>=\d+\.\d+\.\d+,\s?<(\d+)')
_SUMMARY_FIELD_PATTERNS = (
    r'\.summary\.(\w+)',
    r'\$s\.(\w+)',
    r'report_count "\$\{REPORT\}" (\w+)',
    r'has\("(\w+)"\)',
)
_SUMMARY_COUNTS_LIST = re.compile(r'\[((?:"\w+",?\s*)+)\] as \$counts')
_RESULT_FIELD_PATTERNS = (r'\\\(\.(\w+)\s*\|', r'select\(\.(\w+) ==')


class FieldRelease(TypedDict):
    """One entry of the contract map: the release that first provides a report field or behavior."""

    first_release: str | None
    required: bool


@functools.cache
def _read_requirement() -> dict[str, str]:
    """Return the requirement values the way the scripts get them: by sourcing the requirement file."""
    completed = subprocess.run(
        ['bash', '-c', 'source "$1"; printf "%s\\n%s\\n" "${PYTEST_GREMLINS_MINIMUM}" "${PYTEST_GREMLINS_NEXT_MAJOR}"',
         'read-requirement', str(_REQUIREMENT_FILE)],
        capture_output=True, text=True, check=True,
    )
    minimum, next_major = completed.stdout.splitlines()
    return {'PYTEST_GREMLINS_MINIMUM': minimum, 'PYTEST_GREMLINS_NEXT_MAJOR': next_major}


def _minimum_version() -> str:
    return _read_requirement()['PYTEST_GREMLINS_MINIMUM']


def _next_major_version() -> str:
    return _read_requirement()['PYTEST_GREMLINS_NEXT_MAJOR']


def _script_texts() -> dict[Path, str]:
    return {path: path.read_text(encoding='utf-8') for path in sorted(SCRIPTS_DIR.glob('*.sh'))}


def _fields_read_by_scripts() -> set[str]:
    fields: set[str] = set()
    for path, text in _script_texts().items():
        for pattern in _SUMMARY_FIELD_PATTERNS:
            fields.update(f'summary.{name}' for name in re.findall(pattern, text))
        for counts in _SUMMARY_COUNTS_LIST.findall(text):
            fields.update(f'summary.{name}' for name in re.findall(r'\w+', counts))
        if path.name == 'pr-comment.sh':
            for pattern in _RESULT_FIELD_PATTERNS:
                fields.update(f'results.{name}' for name in re.findall(pattern, text))
    return fields


def _contract_releases() -> dict[str, FieldRelease]:
    return json.loads(_CONTRACT_RELEASES_FILE.read_text(encoding='utf-8'))


def _files_that_must_not_repeat_the_requirement() -> list[Path]:
    scripts = [path for path in [*SCRIPTS_DIR.glob('*.sh'), *SCRIPTS_DIR.glob('*.py')] if path != _REQUIREMENT_FILE]
    return [*scripts, ACTION_YML]


@then('no script or action.yml repeats the minimum version as a literal')
def step_minimum_written_once(context: Context) -> None:
    minimum_literal = re.compile(rf'(?<![\d.]){re.escape(_minimum_version())}(?![\d.])')
    files = _files_that_must_not_repeat_the_requirement()
    repeats = [path.name for path in files if minimum_literal.search(path.read_text(encoding='utf-8'))]
    assert not repeats, (
        f'{_minimum_version()} is written as a literal in {repeats}; read it from {_REQUIREMENT_FILE.name}'
    )


@then('no script or action.yml writes a pytest-gremlins version requirement as a literal')
def step_no_requirement_literal(context: Context) -> None:
    files = _files_that_must_not_repeat_the_requirement()
    literals = [path.name for path in files if _REQUIREMENT_LITERAL.search(path.read_text(encoding='utf-8'))]
    assert not literals, f'a pytest-gremlins version requirement is written as a literal in {literals}'


_STUB_PIP = '''#!/usr/bin/env bash
printf '%s\\n' "$@" > "${STUB_PIP_ARGUMENTS_FILE}"
'''


@when('the install script runs with a stub pip')
def step_install_with_stub_pip(context: Context) -> None:
    bin_dir = Path(context.tmpdir) / 'bin'
    bin_dir.mkdir()
    pip = bin_dir / 'pip'
    pip.write_text(_STUB_PIP)
    pip.chmod(0o755)
    capture = Path(context.tmpdir) / 'pip-arguments'
    env = subprocess_env(
        PATH=f'{bin_dir}{os.pathsep}{subprocess_env()["PATH"]}', STUB_PIP_ARGUMENTS_FILE=str(capture),
    )
    completed = subprocess.run(
        ['bash', str(SCRIPTS_DIR / 'install-pytest-gremlins.sh')], cwd=context.tmpdir,
        capture_output=True, text=True, env=env, check=False,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    context.pip_arguments = capture.read_text(encoding='utf-8').splitlines()


@then('pip is asked for the minimum with an upper bound at the next major version')
def step_pip_requirement(context: Context) -> None:
    expected = f'pytest-gremlins>={_minimum_version()},<{_next_major_version()}'
    assert context.pip_arguments == ['install', expected], f'pip was called with {context.pip_arguments}'


@then('every report field the scripts read is mapped to a first release')
def step_fields_mapped(context: Context) -> None:
    fields_read = _fields_read_by_scripts()
    assert {'summary.zapped', 'summary.percentage', 'results.status'} <= fields_read, (
        f'the field extraction no longer finds the fields the scripts read: {sorted(fields_read)}'
    )
    unmapped = sorted(fields_read - set(_contract_releases()))
    assert not unmapped, (
        f'the scripts read {unmapped}, which {_CONTRACT_RELEASES_FILE.name} does not map to a first release; '
        f'find the first pytest-gremlins release that writes each and add it'
    )


@then('the minimum is the newest first release among the required report fields and behaviors')
def step_minimum_matches_required_fields(context: Context) -> None:
    required = {name: Version(entry['first_release']) for name, entry in _contract_releases().items()
                if entry['required'] and entry['first_release']}
    newest = max(required.values())
    assert Version(_minimum_version()) == newest, (
        f'the minimum is {_minimum_version()}, but the newest first release among required fields and behaviors '
        f'is {newest}: {required}'
    )


@then('no required report field is unreleased')
def step_no_unreleased_required_field(context: Context) -> None:
    unreleased = sorted(
        name for name, entry in _contract_releases().items() if entry['required'] and not entry['first_release']
    )
    assert not unreleased, f'required fields no released pytest-gremlins writes: {unreleased}'


def _document_text(name: str) -> str:
    return (REPO_ROOT / name).read_text(encoding='utf-8')


def _cited_versions(text: str) -> list[str]:
    return [match.group('after') or match.group('before') for match in _CITED_VERSION.finditer(text)]


@then('the summary fields the eligibility check requires are the ones the contract map marks required')
def step_eligibility_fields_are_marked_required(context: Context) -> None:
    counts_lists = _SUMMARY_COUNTS_LIST.findall((SCRIPTS_DIR / 'report-eligibility.sh').read_text(encoding='utf-8'))
    assert len(counts_lists) == 1, f'expected one $counts list in report-eligibility.sh, found {counts_lists}'
    required_by_check = {f'summary.{name}' for name in re.findall(r'\w+', counts_lists[0])} | {'summary.percentage'}
    marked_required = {
        name for name, entry in _contract_releases().items() if entry['required'] and name.startswith('summary.')
    }
    assert required_by_check == marked_required, (
        f'report-eligibility.sh requires {sorted(required_by_check)}, '
        f'but {_CONTRACT_RELEASES_FILE.name} marks {sorted(marked_required)} required'
    )


@then('every contract map entry is read by a script or describes a behavior')
def step_contract_entries_are_read(context: Context) -> None:
    fields_read = _fields_read_by_scripts()
    unread = sorted(
        name for name in _contract_releases() if not name.startswith('behavior.') and name not in fields_read
    )
    assert not unread, f'{_CONTRACT_RELEASES_FILE.name} maps fields no script reads: {unread}'


@then('every minimum version the README, CLAUDE.md and CONTRIBUTING.md cite is the minimum')
def step_documents_cite_minimum(context: Context) -> None:
    cited_by_document = {name: _cited_versions(_document_text(name)) for name in _DOCUMENTS_CITING_VERSIONS}
    silent = [name for name in _DOCUMENTS_THAT_MUST_CITE if not cited_by_document[name]]
    assert not silent, f'{silent} cite no minimum version'
    wrong = {
        name: [version for version in cited if version != _minimum_version()]
        for name, cited in cited_by_document.items()
    }
    assert not any(wrong.values()), f'documents cite a version other than {_minimum_version()}: {wrong}'


@then('every upper bound the README, CLAUDE.md and CONTRIBUTING.md cite is the next major version')
def step_documents_cite_next_major(context: Context) -> None:
    cited_by_document = {name: _CITED_UPPER_BOUND.findall(_document_text(name)) for name in _DOCUMENTS_CITING_VERSIONS}
    silent = [name for name in _DOCUMENTS_THAT_MUST_CITE if not cited_by_document[name]]
    assert not silent, f'{silent} cite no upper bound'
    wrong = {
        name: [bound for bound in cited if bound != _next_major_version()] for name, cited in cited_by_document.items()
    }
    assert not any(wrong.values()), f'documents cite an upper bound other than {_next_major_version()}: {wrong}'


@then('the log has an error naming the minimum pytest-gremlins version')
def step_log_names_minimum(context: Context) -> None:
    errors = [line for line in context.log.splitlines() if line.startswith('::error::')]
    assert any(_minimum_version() in error for error in errors), f'no ::error:: line names {_minimum_version()}:\n{context.log}'


_PREFIX_WITH_GREMLINS_INSTALLED = '''#!/usr/bin/env bash
shift
PYTHONPATH="{site}" exec "{python}" "$@"
'''
_PREFIX_WITHOUT_GREMLINS = '''#!/usr/bin/env bash
shift
exec "{python}" -S "$@"
'''


def _write_prefix(context: Context, text: str) -> None:
    prefix = Path(context.tmpdir) / 'prefix'
    prefix.write_text(text)
    prefix.chmod(0o755)
    context.command_prefix = str(prefix)


@given('pytest-gremlins "{installed_version}" is installed where the command prefix runs')
def step_installed_version(context: Context, installed_version: str) -> None:
    site = Path(context.tmpdir) / 'fake-site'
    metadata = site / f'pytest_gremlins-{installed_version}.dist-info'
    metadata.mkdir(parents=True)
    (metadata / 'METADATA').write_text(
        f'Metadata-Version: 2.1\nName: pytest-gremlins\nVersion: {installed_version}\n'
    )
    _write_prefix(context, _PREFIX_WITH_GREMLINS_INSTALLED.format(site=site, python=sys.executable))


@given('pytest-gremlins is not installed where the command prefix runs')
def step_not_installed(context: Context) -> None:
    _write_prefix(context, _PREFIX_WITHOUT_GREMLINS.format(python=sys.executable))


@when('the installed version check runs')
def step_run_version_check(context: Context) -> None:
    env = subprocess_env(INPUT_COMMAND_PREFIX=context.command_prefix)
    context.completed = subprocess.run(
        ['bash', str(SCRIPTS_DIR / 'check-installed-version.sh')], cwd=context.tmpdir,
        capture_output=True, text=True, env=env, check=False,
    )
    context.log = context.completed.stdout + context.completed.stderr


@then('the installed version check {outcome}')
def step_version_check_outcome(context: Context, outcome: str) -> None:
    expected_exit_is_zero = {'passes': True, 'fails': False}[outcome]
    assert (context.completed.returncode == 0) == expected_exit_is_zero, (
        f'expected the check to pass={expected_exit_is_zero}, exit {context.completed.returncode}:\n{context.log}'
    )
