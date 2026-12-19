"""Step definitions for the report-validation scenarios.

These run scripts/parse-report.sh, scripts/ratchet.sh and scripts/pr-comment.sh
directly against fabricated gremlins.json reports, inside a throwaway git
repository whose remote is a local bare repo. No pytest-gremlins run is needed.

The parse and ratchet steps are recorded separately, the way action.yml runs
them: when the parse step fails, the ratchet step never runs. The git state
(local HEAD and the remote's refs) is snapshotted before the scripts run, so a
"ratchet unchanged" assertion proves nothing was committed or pushed, not just
that the working-tree file reads the same.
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
ERROR_PREFIX = '::error::'

_GIT_ISOLATION = {
    'GIT_CONFIG_GLOBAL': os.devnull,
    'GIT_CONFIG_NOSYSTEM': '1',
    'GIT_AUTHOR_NAME': 'bdd',
    'GIT_AUTHOR_EMAIL': 'bdd@example.invalid',
    'GIT_COMMITTER_NAME': 'bdd',
    'GIT_COMMITTER_EMAIL': 'bdd@example.invalid',
}


def _git(cwd, *args):
    completed = subprocess.run(
        ['git', *args], cwd=cwd, check=True, capture_output=True, text=True,
        env={**os.environ, **_GIT_ISOLATION},
    )
    return completed.stdout.strip()


def _init_repository(context, ratchet_value) -> None:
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


def _snapshot_git(context) -> None:
    context.head_before = _git(context.workdir, 'rev-parse', 'HEAD')
    context.remote_before = _git(context.workdir, 'ls-remote', 'origin')


def _write_report(context, text) -> None:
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


def _log_of(completed):
    return completed.stdout + completed.stderr


def _error_messages(context):
    """The ::error:: lines of the log, with the prefix stripped so it cannot satisfy a match."""
    return [line[len(ERROR_PREFIX):] for line in context.log.splitlines() if line.startswith(ERROR_PREFIX)]


# ---------------------------------------------------------------------------
# Given
# ---------------------------------------------------------------------------

@given('a repository whose ratchet file `.gremlins-score` holds {value}')
def step_repo_with_ratchet(context, value) -> None:
    _init_repository(context, value)


@given('a repository with no ratchet file')
def step_repo_without_ratchet(context) -> None:
    _git(context.workdir, 'rm', RATCHET_FILE)
    _git(context.workdir, 'commit', '-m', 'drop ratchet file')
    _git(context.workdir, 'push', 'origin', 'HEAD:main')
    assert not (context.workdir / RATCHET_FILE).exists()


@given('the clone is on a detached HEAD')
def step_detached_head(context) -> None:
    _git(context.workdir, 'checkout', '--detach')
    assert subprocess.run(['git', 'symbolic-ref', '-q', 'HEAD'], cwd=context.workdir).returncode != 0


@given('no gremlins report exists')
def step_no_report(context) -> None:
    assert not context.report.exists()


@given('the gremlins report is empty')
def step_empty_report(context) -> None:
    _write_report(context, '')


@given('the gremlins report contains "{text}"')
def step_report_text_double(context, text) -> None:
    _write_report(context, text)


@given("the gremlins report contains '{text}'")
def step_report_text_single(context, text) -> None:
    _write_report(context, text)


def _summary(total, zapped, survived, timeout, pardoned, error, percentage):
    summary = {
        'percentage': percentage, 'zapped': zapped, 'survived': survived,
        'timeout': timeout, 'total': total, 'pardoned': pardoned,
    }
    if error is not None:
        summary['error'] = error
    return summary


def _write_summary_report(context, summary) -> None:
    context.summary = summary
    _write_report(context, json.dumps({'summary': summary, 'results': []}))


@given('a gremlins report with {total:d} total, {zapped:d} zapped, {survived:d} survived, '
       '{timeout:d} timeout, {pardoned:d} pardoned and {error:d} error')
def step_report_counts(context, total, zapped, survived, timeout, pardoned, error) -> None:
    _write_summary_report(context, _summary(total, zapped, survived, timeout, pardoned, error, 0.0))


@given('a gremlins report with {total:d} total, {zapped:d} zapped, {survived:d} survived, '
       '{timeout:d} timeout, {pardoned:d} pardoned and {error:d} error scoring {score:g}')
def step_report_counts_scored(context, total, zapped, survived, timeout, pardoned, error, score) -> None:
    _write_summary_report(context, _summary(total, zapped, survived, timeout, pardoned, error, score))


@given('a gremlins report with {total:d} total, {zapped:d} zapped, {survived:d} survived, '
       '{timeout:d} timeout, {pardoned:d} pardoned and no error field')
def step_report_counts_without_error_field(context, total, zapped, survived, timeout, pardoned) -> None:
    _write_summary_report(context, _summary(total, zapped, survived, timeout, pardoned, None, 0.0))


@given('a gremlins report with {total:d} total, {zapped:d} zapped, {survived:d} survived, '
       '{timeout:d} timeout, {pardoned:d} pardoned and no error field scoring {score:g}')
def step_report_counts_without_error_field_scored(context, total, zapped, survived, timeout, pardoned, score) -> None:
    _write_summary_report(context, _summary(total, zapped, survived, timeout, pardoned, None, score))


@given('the report summary says evaluation_status is "{status}"')
def step_report_evaluation_status(context, status) -> None:
    _write_summary_report(context, {**context.summary, 'evaluation_status': status})


# ---------------------------------------------------------------------------
# When
# ---------------------------------------------------------------------------

@when('the action parses the report and ratchets')
def step_parse_and_ratchet(context) -> None:
    _snapshot_git(context)
    context.parse = _run_script(context, 'parse-report.sh')
    context.log = _log_of(context.parse)
    context.ratchet = None
    if context.parse.returncode != 0:
        return
    outputs = _outputs(context)
    # action.yml passes the parse outputs straight through; a missing output arrives as ''.
    context.ratchet = _run_script(context, 'ratchet.sh', {
        'INPUT_SCORE': outputs.get('score', ''),
        'INPUT_SCORED': outputs.get('scored', ''),
        'INPUT_RATCHET_FILE': RATCHET_FILE,
    })
    context.log += _log_of(context.ratchet)


_FAKE_CURL = '''#!/usr/bin/env bash
while [[ $# -gt 0 ]]; do
  if [[ "$1" == "-d" ]]; then printf '%s' "$2" > "${CURL_CAPTURE}"; fi
  shift
done
echo '[]'
'''


@when('the PR comment is built')
def step_build_pr_comment(context) -> None:
    bin_dir = Path(context.tmpdir) / 'bin'
    bin_dir.mkdir()
    curl = bin_dir / 'curl'
    curl.write_text(_FAKE_CURL)
    curl.chmod(0o755)
    capture = Path(context.tmpdir) / 'comment.json'
    run = _run_script(context, 'pr-comment.sh', {
        'INPUT_THRESHOLD': '80', 'GITHUB_PR_NUMBER': '1',
        'GITHUB_REPOSITORY': 'o/r', 'GITHUB_TOKEN': 'x',
        'CURL_CAPTURE': str(capture),
    }, path_prefix=str(bin_dir))
    context.log = _log_of(run)
    assert run.returncode == 0, context.log
    context.comment = json.loads(capture.read_text())['body'] if capture.exists() else None


# ---------------------------------------------------------------------------
# Then: step results and log
# ---------------------------------------------------------------------------

@then('the parse step fails and the ratchet step never runs')
def step_parse_fails(context) -> None:
    assert context.parse.returncode != 0, context.log
    assert context.ratchet is None, f'ratchet.sh ran after a failed parse:\n{context.log}'


@then('the parse and ratchet steps both pass')
def step_both_pass(context) -> None:
    assert context.parse.returncode == 0, context.log
    assert context.ratchet is not None, context.log
    assert context.ratchet.returncode == 0, context.log


@then('the parse step passes and the ratchet step fails')
def step_ratchet_fails(context) -> None:
    assert context.parse.returncode == 0, context.log
    assert context.ratchet is not None, context.log
    assert context.ratchet.returncode != 0, context.log


@then('the log has an error naming "{text}"')
def step_log_error_names(context, text) -> None:
    messages = _error_messages(context)
    assert any(text in message for message in messages), f'no ::error:: line names {text!r}:\n{context.log}'


@then('the log has no error')
def step_log_has_no_error(context) -> None:
    assert _error_messages(context) == [], context.log


@then('the log says "{text}"')
def step_log_says(context, text) -> None:
    assert text in context.log, context.log


@then('the log does not say "{text}"')
def step_log_does_not_say(context, text) -> None:
    assert text not in context.log, context.log


# ---------------------------------------------------------------------------
# Then: GITHUB_OUTPUT
# ---------------------------------------------------------------------------

@then('no step outputs are written')
def step_no_outputs(context) -> None:
    assert context.output_file.read_text() == '', context.output_file.read_text()


@then('no score output is written')
def step_no_score_output(context) -> None:
    assert 'score' not in _outputs(context), context.output_file.read_text()


@then('the score output is {score}')
def step_score_output(context, score) -> None:
    assert _outputs(context).get('score') == score, context.output_file.read_text()


@then('the error output is {count:d}')
def step_error_output(context, count) -> None:
    assert _outputs(context).get('error') == str(count), context.output_file.read_text()


@then('the output "{name}" is "{value}"')
def step_named_output(context, name, value) -> None:
    assert _outputs(context).get(name) == value, context.output_file.read_text()


# ---------------------------------------------------------------------------
# Then: ratchet file and git state
# ---------------------------------------------------------------------------

def _assert_git_untouched(context) -> None:
    assert _git(context.workdir, 'rev-parse', 'HEAD') == context.head_before, 'a commit was made'
    assert _git(context.workdir, 'ls-remote', 'origin') == context.remote_before, 'the remote was pushed to'
    status = _git(context.workdir, 'status', '--porcelain', '--', RATCHET_FILE)
    assert status == '', f'{RATCHET_FILE} has uncommitted changes: {status!r}'


@then('the ratchet file still holds {value}')
def step_ratchet_unchanged(context, value) -> None:
    assert (context.workdir / RATCHET_FILE).read_text().strip() == value
    _assert_git_untouched(context)


@then('the ratchet file is raised to {value}, committed and pushed')
def step_ratchet_raised(context, value) -> None:
    assert (context.workdir / RATCHET_FILE).read_text().strip() == value
    head = _git(context.workdir, 'rev-parse', 'HEAD')
    new_commits = _git(context.workdir, 'rev-list', '--count', f'{context.head_before}..{head}')
    assert new_commits == '1', f'expected exactly one ratchet commit, found {new_commits}'
    assert _git(context.workdir, 'show', f'HEAD:{RATCHET_FILE}') == value
    remote_shas = [line.split('\t')[0] for line in _git(context.workdir, 'ls-remote', 'origin').splitlines()]
    assert head in remote_shas, f'ratchet commit {head} was not pushed: {remote_shas}'


@then('no ratchet file exists')
def step_no_ratchet_file(context) -> None:
    assert not (context.workdir / RATCHET_FILE).exists()
    _assert_git_untouched(context)


# ---------------------------------------------------------------------------
# Then: PR comment
# ---------------------------------------------------------------------------

def _posted_comment(context):
    assert context.comment is not None, f'no comment was posted:\n{context.log}'
    return context.comment


@then('no PR comment is posted')
def step_no_comment(context) -> None:
    assert context.comment is None, context.comment


@then('the comment has a table row "{row}"')
def step_comment_row(context, row) -> None:
    assert row in _posted_comment(context), context.comment


@then('the comment says "{text}"')
def step_comment_says(context, text) -> None:
    assert text in _posted_comment(context), context.comment


@then('the comment does not say "{text}"')
def step_comment_lacks(context, text) -> None:
    assert text not in _posted_comment(context), context.comment


@then('the README does not say "{text}"')
def step_readme_does_not_say(context, text) -> None:
    readme = ' '.join((REPO_ROOT / 'README.md').read_text().split())
    assert text not in readme, f'README.md still says: {text}'
