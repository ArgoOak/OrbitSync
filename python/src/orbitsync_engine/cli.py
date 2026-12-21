"""Command-line interface for the OrbitSync engine."""

import argparse
import json
from collections.abc import Sequence
from dataclasses import asdict

from .api import DISTRIBUTION, __version__, get_engine_info


def main(argv: Sequence[str] | None = None) -> int:
    """Run an engine command. Argparse handles help and usage errors."""
    parser = argparse.ArgumentParser(
        prog=DISTRIBUTION, description="OrbitSync planning engine", allow_abbrev=False
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(required=True)
    info = commands.add_parser("info", help="Show engine and Python versions", allow_abbrev=False)
    info.add_argument("--json", action="store_true", help="Print a JSON object")
    args = parser.parse_args(argv)

    details = get_engine_info()
    if args.json:
        print(json.dumps(asdict(details), sort_keys=True))
    else:
        print(f"{details.name} {details.version}")
        print(f"{details.python_implementation} {details.python_version}")
    return 0
