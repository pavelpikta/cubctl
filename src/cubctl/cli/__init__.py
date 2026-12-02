#!/usr/bin/env python3
"""Command-line interface for the CUB REST API."""

from __future__ import annotations

import argparse

from ..config import DEFAULT_ENV_FILE, load_env_file
from .commands import (
    accounts, backup, bookmarks, card, collections, config_cmd, device, introspect, migrate,
    notice, notifications, profiles, reactions, timeline, users,
)
from .context import add_auth_arguments, build_auth_parent, build_common_parent
from .spec_commands import register_spec_commands

# Registration order is the order shown in `cubctl --help`.
COMMANDS = (
    device, accounts, config_cmd, migrate, backup, bookmarks, card, collections, notice,
    notifications, profiles, reactions, timeline, users, introspect,
)


def build_parser() -> argparse.ArgumentParser:
    from .. import __version__

    parser = argparse.ArgumentParser(
        prog="cubctl",
        description="CUB REST API CLI — https://cub.best/developer/",
    )
    parser.add_argument("--version", action="version", version=f"cubctl {__version__}")
    add_auth_arguments(parser)
    sub = parser.add_subparsers(dest="command", required=True)
    auth_parent = build_auth_parent()
    common_parent = build_common_parent()
    for module in COMMANDS:
        module.register(sub, auth_parent, common_parent)
    register_spec_commands(sub, auth_parent)
    parser.set_defaults(root_parser=parser)
    return parser


def main(argv: list[str] | None = None) -> int:
    if DEFAULT_ENV_FILE.exists():
        try:
            load_env_file()
        except (FileNotFoundError, ValueError):
            pass
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
