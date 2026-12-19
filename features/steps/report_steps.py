"""Step definitions for the report-validation scenarios.

These run scripts/parse-report.sh, scripts/ratchet.sh and scripts/pr-comment.sh
directly against fabricated gremlins.json reports, inside a throwaway git
repository whose remote is a local bare repo. No pytest-gremlins run is needed.
"""
import json
import os
import subprocess
from pathlib import Path

from behave import given, then, when

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = REPO_ROOT / 'scripts'
REPORT_RELATIVE_PATH = Path('coverage/gremlins/gremlins.json')
RATCHET_FILE = '.gremlins-score'

_GIT_ISOLATION = {
    'GIT_CONFIG_GLOBAL': os.devnull,
    'GIT_CONFIG_NOSYSTEM': '1',
    'GIT_AUTHOR_NAME': 'bdd',
    'GIT_AUTHOR_EMAIL': 'bdd@example.invalid',
    'GIT_COMMITTER_NAME': 'bdd',
    'GIT_COMMITTER_EMAIL': 'bdd@example.invalid',
}


def _git(cwd, *args):
    subprocess.run(
        ['git', *args], cwd=cwd, check=True, capture_output=True,
        env={**os.environ, **_GIT_ISOLATION},
    )


def _init_repository(context, ratchet_value):
    remote = Path(context.tmpdir) / 'remote.git'
    workdir = Path(context.tmpdir) / 'work'
    _git(context.tmpdir, 'init', '--bare', '--initial-branch=main', str(remote))
    _git(context.tmpdir, 'clone', str(remote), str(workdir))
    (workdir / 'README').write_text('bdd\n')
    if ratchet_value is not None:
        (workdir / RATCHET_FILE).write_text(f'{ratchet_value}\n')
    _git(workdir, 'add', '.')
    _git(workdir, 'commit', '-m', 'initial')
    _git(workdir, 'push', '-u', 'origin', 'HEAD:main')
    context.workdir = workdir
    context.output_file = Path(context.tmpdir) / 'github_output'
    context.output_file.write_text('')
    context.report = workdir / REPORT_RELATIVE_PATH


def _write_report(context, text):
    context.report.parent.mkdir(parents=True, exist_ok=True)
    context.report.write_text(text)


def _run_script(context, script, extra_env=None, path_prefix=None):
    env = {**os.environ, **_GIT_ISOLATION,
           'GITHUB_OUTPUT': str(context.output_file)}
    env.update(extra_env or {})
    if path_prefix:
        env['PATH'] = f'{path_prefix}{os.pathsep}{env["PATH"]}'
    return subprocess.run(
        ['bash', str(SCRIPTS / script)], cwd=context.workdir,
        capture_output=True, text=True, env=env,
    )


def _outputs(context):
    pairs = (line.split('=', 1) for line in context.output_file.read_text().splitlines() if '=' in line)
    return dict(pairs)


@given('a repository whose ratchet file `.gremlins-score` holds {value}')
def step_repo_with_ratchet(context, value):
    _init_repository(context, value)


@given('a repository with no ratchet file')
def step_repo_without_ratchet(context):
    _git(context.workdir, 'rm', RATCHET_FILE)
    _git(context.workdir, 'commit', '-m', 'drop ratchet file')
    _git(context.workdir, 'push', 'origin', 'HEAD:main')


@given('no gremlins report exists')
def step_no_report(context):
    assert not context.report.exists()


@given('the gremlins report is empty')
def step_empty_report(context):
    _write_report(context, '')


@given('the gremlins report contains "{text}"')
def step_report_text_double(context, text):
    _write_report(context, text)


@given("the gremlins report contains '{text}'")
def step_report_text_single(context, text):
    _write_report(context, text)


def _summary(total, zapped, survived, timeout, pardoned, error, percentage):
    summary = {
        'percentage': percentage, 'zapped': zapped, 'survived': survived,
        'timeout': timeout, 'total': total, 'pardoned': pardoned,
    }
    if error is not None:
        summary['error'] = error
    return summary


def _write_summary_report(context, summary):
    context.summary = summary
    _write_report(context, json.dumps({'summary': summary, 'results': []}))


@given('a gremlins report with {total:d} total, {zapped:d} zapped, {survived:d} survived, '
       '{timeout:d} timeout, {pardoned:d} pardoned and {error:d} error')
def step_report_counts(context, total, zapped, survived, timeout, pardoned, error):
    _write_summary_report(context, _summary(total, zapped, survived, timeout, pardoned, error, 0.0))


@given('a gremlins report with {total:d} total, {zapped:d} zapped, {survived:d} survived, '
       '{timeout:d} timeout, {pardoned:d} pardoned and {error:d} error scoring {score:g}')
def step_report_counts_scored(context, total, zapped, survived, timeout, pardoned, error, score):
    _write_summary_report(context, _summary(total, zapped, survived, timeout, pardoned, error, score))


@given('a gremlins report with {total:d} total, {zapped:d} zapped, {survived:d} survived, '
       '{timeout:d} timeout, {pardoned:d} pardoned and no error field')
def step_report_counts_without_error_field(context, total, zapped, survived, timeout, pardoned):
    _write_summary_report(context, _summary(total, zapped, survived, timeout, pardoned, None, 0.0))


@given('the report summary says evaluation_status is "{status}"')
def step_report_evaluation_status(context, status):
    _write_summary_report(context, {**context.summary, 'evaluation_status': status})


@when('the action parses the report and ratchets')
def step_parse_and_ratchet(context):
    parse = _run_script(context, 'parse-report.sh')
    context.result = parse
    context.log = _log_of(parse)
    if parse.returncode != 0:
        return
    outputs = _outputs(context)
    context.result = _run_script(context, 'ratchet.sh', {
        'INPUT_SCORE': outputs.get('score', ''),
        'INPUT_EVALUATED': outputs.get('evaluated', 'true'),
        'INPUT_RATCHET_FILE': RATCHET_FILE,
    })
    context.log += _log_of(context.result)


_FAKE_CURL = '''#!/usr/bin/env bash
while [[ $# -gt 0 ]]; do
  if [[ "$1" == "-d" ]]; then printf '%s' "$2" > "${CURL_CAPTURE}"; fi
  shift
done
echo '[]'
'''


@when('the PR comment is built')
def step_build_pr_comment(context):
    bin_dir = Path(context.tmpdir) / 'bin'
    bin_dir.mkdir()
    curl = bin_dir / 'curl'
    curl.write_text(_FAKE_CURL)
    curl.chmod(0o755)
    capture = Path(context.tmpdir) / 'comment.json'
    context.result = _run_script(context, 'pr-comment.sh', {
        'INPUT_THRESHOLD': '80', 'GITHUB_PR_NUMBER': '1',
        'GITHUB_REPOSITORY': 'o/r', 'GITHUB_TOKEN': 'x',
        'CURL_CAPTURE': str(capture),
    }, path_prefix=str(bin_dir))
    assert context.result.returncode == 0, context.result.stderr
    context.comment = json.loads(capture.read_text())['body']


def _log_of(completed):
    return completed.stdout + completed.stderr


def _log(context):
    return getattr(context, 'log', None) or _log_of(context.result)


@then('the script exits non-zero')
def step_exit_nonzero(context):
    assert context.result.returncode != 0, _log(context)


@then('the script exits zero')
def step_exit_zero(context):
    assert context.result.returncode == 0, _log(context)


@then('the log has an error naming "{text}"')
def step_log_error_names(context, text):
    error_lines = [line for line in _log(context).splitlines() if line.startswith('::error::')]
    assert any(text in line for line in error_lines), f'no ::error:: line names {text!r}:\n{_log(context)}'


@then('the log says "{text}"')
def step_log_says(context, text):
    assert text in _log(context), _log(context)


@then('no score output is written')
def step_no_score_output(context):
    assert 'score' not in _outputs(context), context.output_file.read_text()


@then('the score output is {score}')
def step_score_output(context, score):
    assert _outputs(context).get('score') == score, context.output_file.read_text()


@then('the error output is {count:d}')
def step_error_output(context, count):
    assert _outputs(context).get('error') == str(count), context.output_file.read_text()


@then('the ratchet file still holds {value}')
def step_ratchet_unchanged(context, value):
    assert (context.workdir / RATCHET_FILE).read_text().strip() == value


@then('the ratchet file holds {value}')
def step_ratchet_holds(context, value):
    assert (context.workdir / RATCHET_FILE).read_text().strip() == value


@then('no ratchet file exists')
def step_no_ratchet_file(context):
    assert not (context.workdir / RATCHET_FILE).exists()


@then('the comment has a table row "{row}"')
def step_comment_row(context, row):
    assert row in context.comment, context.comment


@then('the comment says "{text}"')
def step_comment_says(context, text):
    assert text in context.comment, context.comment


@then('the comment does not say "{text}"')
def step_comment_lacks(context, text):
    assert text not in context.comment, context.comment
