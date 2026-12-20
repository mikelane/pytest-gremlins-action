"""Fail with a workflow ::error:: when a distribution is missing or older than a minimum version.

Usage: check_installed_version.py DISTRIBUTION MINIMUM
"""
import sys
from importlib.metadata import PackageNotFoundError, version


def main(distribution: str, minimum: str) -> int:
    try:
        installed = version(distribution)
    except PackageNotFoundError:
        print(
            f'::error::{distribution} is not installed in the environment that runs pytest, but this action needs '
            f'{distribution}>={minimum}. Install it there, or set skip-install to false.'
        )
        return 1

    from packaging.version import Version

    if Version(installed) < Version(minimum):
        print(
            f'::error::{distribution} {installed} is installed, but this action needs {distribution}>={minimum}. '
            f'Upgrade it in the environment that runs pytest; skip-install is true, so the action did not install it.'
        )
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2]))
