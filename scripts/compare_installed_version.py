"""Compare the installed version of a distribution with the range the action supports.

The result is reported as GitHub workflow commands on stdout. The exit status says what happened:
0 when the version is at least the minimum, 1 when it is older or the distribution is missing, and 2 when the
check itself could not run (wrong arguments, no ``packaging`` module, a version string that cannot be parsed).

Usage: compare_installed_version.py DISTRIBUTION MINIMUM NEXT_MAJOR COMMAND_PREFIX
"""
import sys
from importlib.metadata import PackageNotFoundError, version

_EXIT_SUPPORTED = 0
_EXIT_UNSUPPORTED = 1
_EXIT_CANNOT_CHECK = 2
_USAGE = 'usage: compare_installed_version.py DISTRIBUTION MINIMUM NEXT_MAJOR COMMAND_PREFIX'


def _not_installed_message(distribution: str, minimum: str, command_prefix: str) -> str:
    if command_prefix:
        advice = f'Install it in the environment that command-prefix {command_prefix!r} runs.'
    else:
        advice = 'Install it there, or set skip-install to false.'
    return (
        f'::error::{distribution} is not installed for {sys.executable}, the interpreter that ran this check, but '
        f'this action needs {distribution}>={minimum}. {advice}'
    )


def main(arguments: list[str]) -> int:
    if len(arguments) != 4:
        print(_USAGE, file=sys.stderr)
        return _EXIT_CANNOT_CHECK
    distribution, minimum, next_major, command_prefix = arguments

    try:
        installed = version(distribution)
    except PackageNotFoundError:
        print(_not_installed_message(distribution, minimum, command_prefix))
        return _EXIT_UNSUPPORTED

    try:
        from packaging.version import InvalidVersion, Version
    except ImportError:
        print(
            f'::error::The packaging module is not importable by {sys.executable}, so the installed {distribution} '
            f'version {installed} cannot be compared with {minimum}. Install packaging in the environment that '
            f'runs pytest.'
        )
        return _EXIT_CANNOT_CHECK

    try:
        installed_version = Version(installed)
    except InvalidVersion:
        print(
            f'::error::{distribution} reports the version {installed!r}, which is not a valid version, so it '
            f'cannot be compared with {minimum}. Reinstall {distribution} in the environment that runs pytest.'
        )
        return _EXIT_CANNOT_CHECK

    if installed_version < Version(minimum):
        print(
            f'::error::{distribution} {installed} is installed, but this action needs {distribution}>={minimum}. '
            f'Upgrade it in the environment that runs pytest; skip-install is true, so the action did not install it.'
        )
        return _EXIT_UNSUPPORTED

    if installed_version >= Version(next_major):
        print(
            f'::warning::{distribution} {installed} is installed, a major version this action has not been tested '
            f'with: it supports {distribution}>={minimum},<{next_major}. The run continues.'
        )
    print(f'{distribution} {installed} is installed and satisfies >={minimum}')
    return _EXIT_SUPPORTED


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
